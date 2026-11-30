from __future__ import annotations

import re

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import encrypt_text
from app.models.enums import (
    ApplicationStatus,
    PaymentAccountStatus,
    RoleCode,
    SellerProfileStatus,
    SellerType,
    StoreStatus,
)
from app.models.seller import (
    SellerApplication,
    SellerDocument,
    SellerPaymentAccount,
    SellerProfile,
    Store,
)
from app.models.user import Role, User, UserRole
from app.seller.storage import build_signed_url, store_private_document


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:120] or "store"


class SellerService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_profile_for_user(self, user_id: str) -> SellerProfile | None:
        return await self.db.scalar(
            select(SellerProfile)
            .options(
                selectinload(SellerProfile.applications).selectinload(SellerApplication.documents),
                selectinload(SellerProfile.store),
                selectinload(SellerProfile.payment_accounts),
            )
            .where(SellerProfile.user_id == user_id)
        )

    async def submit_application(
        self,
        user: User,
        *,
        seller_type: SellerType,
        legal_name: str,
        business_type: str | None,
        trade_licence: str | None,
        tax_id: str | None,
        notes: str | None,
    ) -> SellerApplication:
        profile = await self.get_profile_for_user(user.id)
        if profile is None:
            profile = SellerProfile(
                user_id=user.id,
                seller_type=seller_type,
                status=SellerProfileStatus.PENDING,
                legal_name=legal_name,
                business_type=business_type,
                trade_licence=trade_licence,
                tax_id=tax_id,
            )
            self.db.add(profile)
            await self.db.flush()
        else:
            if profile.status in {SellerProfileStatus.APPROVED, SellerProfileStatus.PENDING}:
                open_app = next(
                    (
                        a
                        for a in profile.applications
                        if a.status
                        in {ApplicationStatus.PENDING, ApplicationStatus.UNDER_REVIEW}
                    ),
                    None,
                )
                if open_app:
                    raise HTTPException(
                        status.HTTP_409_CONFLICT, "An application is already in progress"
                    )
            profile.seller_type = seller_type
            profile.legal_name = legal_name
            profile.business_type = business_type
            profile.trade_licence = trade_licence
            profile.tax_id = tax_id
            profile.status = SellerProfileStatus.PENDING

        application = SellerApplication(
            seller_profile_id=profile.id,
            status=ApplicationStatus.PENDING,
            notes=notes,
        )
        self.db.add(application)
        await self.db.commit()
        return await self._get_application(application.id)

    async def _get_application(self, application_id: str) -> SellerApplication:
        application = await self.db.scalar(
            select(SellerApplication)
            .options(
                selectinload(SellerApplication.documents),
                selectinload(SellerApplication.seller_profile),
            )
            .where(SellerApplication.id == application_id)
        )
        if application is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found")
        return application

    async def add_document(
        self, user: User, application_id: str, *, doc_type: str, upload: UploadFile
    ) -> SellerDocument:
        application = await self._get_application(application_id)
        if application.seller_profile.user_id != user.id:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Not your application")
        if application.status not in {
            ApplicationStatus.PENDING,
            ApplicationStatus.UNDER_REVIEW,
            ApplicationStatus.REJECTED,
        }:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cannot attach documents now")

        storage_key, content_type, original = await store_private_document(
            upload, owner_id=user.id
        )
        document = SellerDocument(
            application_id=application.id,
            doc_type=doc_type,
            storage_key=storage_key,
            content_type=content_type,
            original_filename=original,
        )
        self.db.add(document)
        await self.db.commit()
        await self.db.refresh(document)
        return document

    async def create_store(self, user: User, *, name: str, description: str | None) -> Store:
        profile = await self.get_profile_for_user(user.id)
        if profile is None or profile.status != SellerProfileStatus.APPROVED:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Seller must be approved")
        if profile.store is not None:
            raise HTTPException(status.HTTP_409_CONFLICT, "Store already exists")

        slug = _slugify(name)
        exists = await self.db.scalar(select(Store).where(Store.slug == slug))
        if exists:
            slug = f"{slug}-{profile.id[:8]}"

        store = Store(
            seller_profile_id=profile.id,
            name=name,
            slug=slug,
            description=description,
            status=StoreStatus.ACTIVE,
        )
        self.db.add(store)
        await self.db.commit()
        await self.db.refresh(store)
        return store

    async def register_payment_account(
        self,
        user: User,
        *,
        provider: str,
        credentials_json: str | None,
        use_sandbox: bool,
    ) -> SellerPaymentAccount:
        profile = await self.get_profile_for_user(user.id)
        if profile is None or profile.status != SellerProfileStatus.APPROVED:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Seller must be approved")

        if use_sandbox or not credentials_json:
            account = SellerPaymentAccount(
                seller_profile_id=profile.id,
                provider=provider,
                status=PaymentAccountStatus.SANDBOX,
                credentials_encrypted=None,
                is_sandbox=True,
            )
        else:
            account = SellerPaymentAccount(
                seller_profile_id=profile.id,
                provider=provider,
                status=PaymentAccountStatus.ACTIVE,
                credentials_encrypted=encrypt_text(credentials_json),
                is_sandbox=False,
            )
        self.db.add(account)
        await self.db.commit()
        await self.db.refresh(account)
        return account

    async def list_applications(self, *, status_filter: str | None = None) -> list[SellerApplication]:
        stmt = select(SellerApplication).options(
            selectinload(SellerApplication.documents),
            selectinload(SellerApplication.seller_profile),
        )
        if status_filter:
            stmt = stmt.where(SellerApplication.status == status_filter)
        stmt = stmt.order_by(SellerApplication.created_at.desc())
        rows = await self.db.scalars(stmt)
        return list(rows)

    async def review_application(
        self,
        admin: User,
        application_id: str,
        *,
        action: str,
        reason: str | None,
    ) -> SellerApplication:
        application = await self._get_application(application_id)
        profile = application.seller_profile
        from datetime import UTC, datetime

        now = datetime.now(UTC)
        action = action.upper()
        if action == "UNDER_REVIEW":
            application.status = ApplicationStatus.UNDER_REVIEW
            profile.status = SellerProfileStatus.PENDING
        elif action == "APPROVE":
            application.status = ApplicationStatus.APPROVED
            profile.status = SellerProfileStatus.APPROVED
            role_code = (
                RoleCode.BUSINESS_SELLER
                if profile.seller_type == SellerType.BUSINESS
                else RoleCode.INDIVIDUAL_SELLER
            )
            role = await self.db.scalar(select(Role).where(Role.code == role_code))
            if role is None:
                raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Seller role missing")
            existing = await self.db.scalar(
                select(UserRole).where(
                    UserRole.user_id == profile.user_id, UserRole.role_id == role.id
                )
            )
            if existing is None:
                self.db.add(UserRole(user_id=profile.user_id, role_id=role.id))
        elif action == "REJECT":
            application.status = ApplicationStatus.REJECTED
            profile.status = SellerProfileStatus.REJECTED
        elif action == "SUSPEND":
            application.status = ApplicationStatus.SUSPENDED
            profile.status = SellerProfileStatus.SUSPENDED
        else:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unknown review action")

        application.reviewed_by = admin.id
        application.reviewed_at = now
        if reason:
            application.notes = reason
        await self.db.commit()
        return await self._get_application(application_id)

    @staticmethod
    def document_public_view(document: SellerDocument) -> dict:
        return {
            "id": document.id,
            "doc_type": document.doc_type,
            "original_filename": document.original_filename,
            "content_type": document.content_type,
            "signed_url": build_signed_url(document.storage_key),
        }
