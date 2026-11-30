from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.security import hash_otp, hash_password, hash_token, new_token, verify_password
from app.identity.otp import generate_otp_code, get_otp_provider
from app.models.enums import AccountStatus, OtpChannel, OtpPurpose, RoleCode
from app.models.user import OtpChallenge, Role, Session, User, UserRole


class IdentityService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.otp = get_otp_provider()

    async def _get_role(self, code: str) -> Role:
        role = await self.db.scalar(select(Role).where(Role.code == code))
        if role is None:
            raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Role seed missing")
        return role

    async def register(
        self,
        *,
        password: str,
        email: str | None,
        mobile: str | None,
        full_name: str | None,
    ) -> tuple[User, OtpChallenge, str | None]:
        if not email and not mobile:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Email or mobile is required")
        if len(password) < 8:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Password must be at least 8 characters")

        clauses = []
        if email:
            clauses.append(User.email == email)
        if mobile:
            clauses.append(User.mobile == mobile)
        if clauses:
            existing = await self.db.scalar(select(User).where(or_(*clauses)))
            if existing:
                raise HTTPException(status.HTTP_409_CONFLICT, "Account already exists")

        user = User(
            email=email,
            mobile=mobile,
            full_name=full_name,
            password_hash=hash_password(password),
            status=AccountStatus.PENDING_VERIFICATION,
        )
        self.db.add(user)
        await self.db.flush()

        buyer = await self._get_role(RoleCode.BUYER)
        self.db.add(UserRole(user_id=user.id, role_id=buyer.id))

        challenge, mock_code = await self._create_otp(
            user=user,
            purpose=OtpPurpose.REGISTER,
            channel=OtpChannel.EMAIL if email else OtpChannel.MOBILE,
            destination=email or mobile or "",
        )
        await self.db.commit()
        user = await self.db.scalar(
            select(User).options(selectinload(User.roles)).where(User.id == user.id)
        )
        assert user is not None
        return user, challenge, mock_code

    async def _create_otp(
        self,
        *,
        user: User,
        purpose: OtpPurpose,
        channel: OtpChannel,
        destination: str,
    ) -> tuple[OtpChallenge, str | None]:
        code = generate_otp_code()
        challenge = OtpChallenge(
            user_id=user.id,
            channel=channel,
            destination=destination,
            purpose=purpose,
            code_hash=hash_otp(code),
            expires_at=datetime.now(UTC) + timedelta(minutes=settings.otp_ttl_minutes),
        )
        self.db.add(challenge)
        await self.db.flush()
        await self.otp.send(
            channel=channel, destination=destination, code=code, purpose=purpose
        )
        mock_code = code if settings.otp_provider == "dev" else None
        return challenge, mock_code

    async def verify_otp(
        self,
        *,
        challenge_id: str,
        code: str,
        expected_purpose: OtpPurpose | None = None,
    ) -> User:
        challenge = await self.db.get(OtpChallenge, challenge_id)
        if challenge is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "OTP challenge not found")
        if expected_purpose and challenge.purpose != expected_purpose:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "OTP purpose mismatch")
        if challenge.consumed_at is not None:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "OTP already used")
        expires = challenge.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=UTC)
        if expires < datetime.now(UTC):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "OTP expired")
        if challenge.attempts >= settings.otp_max_attempts:
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many OTP attempts")

        challenge.attempts += 1
        if challenge.code_hash != hash_otp(code):
            await self.db.commit()
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid OTP")

        challenge.consumed_at = datetime.now(UTC)
        user = await self.db.scalar(
            select(User).options(selectinload(User.roles)).where(User.id == challenge.user_id)
        )
        if user is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")

        if challenge.purpose == OtpPurpose.REGISTER and user.status == AccountStatus.PENDING_VERIFICATION:
            user.status = AccountStatus.ACTIVE

        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def login(self, *, identifier: str, password: str) -> tuple[User, str]:
        user = await self.db.scalar(
            select(User)
            .options(selectinload(User.roles))
            .where(or_(User.email == identifier, User.mobile == identifier))
        )
        if user is None or not verify_password(user.password_hash, password):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")
        if user.status == AccountStatus.SUSPENDED:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Account suspended")
        if user.status == AccountStatus.CLOSED:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Account closed")
        if user.status == AccountStatus.PENDING_VERIFICATION:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Verify OTP before login")

        token = new_token()
        session = Session(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=datetime.now(UTC) + timedelta(hours=settings.session_ttl_hours),
        )
        self.db.add(session)
        await self.db.commit()
        return user, token

    async def logout(self, token: str | None) -> None:
        if not token:
            return
        session = await self.db.scalar(
            select(Session).where(Session.token_hash == hash_token(token))
        )
        if session and session.revoked_at is None:
            session.revoked_at = datetime.now(UTC)
            await self.db.commit()

    async def resolve_session(self, token: str | None) -> User | None:
        if not token:
            return None
        session = await self.db.scalar(
            select(Session)
            .options(selectinload(Session.user).selectinload(User.roles))
            .where(Session.token_hash == hash_token(token), Session.revoked_at.is_(None))
        )
        if session is None:
            return None
        expires = session.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=UTC)
        if expires < datetime.now(UTC):
            return None
        return session.user

    async def request_password_reset(self, *, identifier: str) -> tuple[OtpChallenge | None, str | None]:
        user = await self.db.scalar(
            select(User).where(or_(User.email == identifier, User.mobile == identifier))
        )
        if user is None:
            return None, None
        channel = OtpChannel.EMAIL if user.email == identifier else OtpChannel.MOBILE
        destination = user.email or user.mobile or identifier
        challenge, mock_code = await self._create_otp(
            user=user,
            purpose=OtpPurpose.PASSWORD_RESET,
            channel=channel,
            destination=destination,
        )
        await self.db.commit()
        return challenge, mock_code

    async def confirm_password_reset(
        self, *, challenge_id: str, code: str, new_password: str
    ) -> None:
        if len(new_password) < 8:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Password must be at least 8 characters")
        user = await self.verify_otp(
            challenge_id=challenge_id,
            code=code,
            expected_purpose=OtpPurpose.PASSWORD_RESET,
        )
        user.password_hash = hash_password(new_password)
        # revoke sessions
        sessions = await self.db.scalars(
            select(Session).where(Session.user_id == user.id, Session.revoked_at.is_(None))
        )
        now = datetime.now(UTC)
        for session in sessions:
            session.revoked_at = now
        await self.db.commit()
