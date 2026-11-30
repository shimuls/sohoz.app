from typing import Annotated

from fastapi import APIRouter, Cookie, Response

from app.api.deps import DbSession
from app.core.config import settings
from app.identity.service import IdentityService
from app.schemas.auth import (
    LoginRequest,
    OtpChallengeResponse,
    PasswordResetConfirm,
    PasswordResetRequest,
    RegisterRequest,
    RegisterResponse,
    UserOut,
    VerifyOtpRequest,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.is_production,
        max_age=settings.session_ttl_hours * 3600,
        path="/",
    )


def _clear_session_cookie(response: Response) -> None:
    response.delete_cookie(key=settings.session_cookie_name, path="/")


@router.post("/register", response_model=RegisterResponse)
async def register(payload: RegisterRequest, db: DbSession) -> RegisterResponse:
    identity = IdentityService(db)
    user, challenge, mock_otp = await identity.register(
        password=payload.password,
        email=str(payload.email) if payload.email else None,
        mobile=payload.mobile,
        full_name=payload.full_name,
    )
    return RegisterResponse(
        user=UserOut.model_validate(user),
        challenge_id=challenge.id,
        mock_otp=mock_otp,
    )


@router.post("/verify-otp", response_model=UserOut)
async def verify_otp(payload: VerifyOtpRequest, db: DbSession) -> UserOut:
    identity = IdentityService(db)
    user = await identity.verify_otp(challenge_id=payload.challenge_id, code=payload.code)
    return UserOut.model_validate(user)


@router.post("/login", response_model=UserOut)
async def login(payload: LoginRequest, response: Response, db: DbSession) -> UserOut:
    identity = IdentityService(db)
    user, token = await identity.login(identifier=payload.identifier, password=payload.password)
    _set_session_cookie(response, token)
    return UserOut.model_validate(user)


@router.post("/logout")
async def logout(
    response: Response,
    db: DbSession,
    sohoz_session: Annotated[str | None, Cookie(alias=settings.session_cookie_name)] = None,
) -> dict[str, str]:
    identity = IdentityService(db)
    await identity.logout(sohoz_session)
    _clear_session_cookie(response)
    return {"status": "ok"}


@router.post("/password-reset/request", response_model=OtpChallengeResponse)
async def password_reset_request(
    payload: PasswordResetRequest, db: DbSession
) -> OtpChallengeResponse:
    identity = IdentityService(db)
    challenge, mock_otp = await identity.request_password_reset(identifier=payload.identifier)
    return OtpChallengeResponse(
        challenge_id=challenge.id if challenge else None,
        mock_otp=mock_otp,
        message="If the account exists, an OTP was sent.",
    )


@router.post("/password-reset/confirm")
async def password_reset_confirm(payload: PasswordResetConfirm, db: DbSession) -> dict[str, str]:
    identity = IdentityService(db)
    await identity.confirm_password_reset(
        challenge_id=payload.challenge_id,
        code=payload.code,
        new_password=payload.new_password,
    )
    return {"status": "ok"}
