from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import DbSession, require_roles
from app.models.enums import RoleCode
from app.models.user import User
from app.schemas.sellers import (
    DocumentOut,
    ReviewApplicationRequest,
    SellerApplicationOut,
)
from app.seller.service import SellerService

router = APIRouter(prefix="/admin", tags=["admin"])

AdminUser = Annotated[
    User,
    Depends(
        require_roles(
            RoleCode.ADMIN,
            RoleCode.SUPER_ADMIN,
            RoleCode.COMPLIANCE_OPERATOR,
        )
    ),
]


@router.get("/seller-applications", response_model=list[SellerApplicationOut])
async def list_applications(
    admin: AdminUser,
    db: DbSession,
    status: str | None = Query(default=None),
) -> list[SellerApplicationOut]:
    _ = admin
    service = SellerService(db)
    apps = await service.list_applications(status_filter=status)
    return [
        SellerApplicationOut(
            id=a.id,
            status=a.status,
            notes=a.notes,
            documents=[DocumentOut(**service.document_public_view(d)) for d in a.documents],
        )
        for a in apps
    ]


@router.post("/seller-applications/{application_id}/review", response_model=SellerApplicationOut)
async def review_application(
    application_id: str,
    payload: ReviewApplicationRequest,
    admin: AdminUser,
    db: DbSession,
) -> SellerApplicationOut:
    service = SellerService(db)
    application = await service.review_application(
        admin,
        application_id,
        action=payload.action,
        reason=payload.reason,
    )
    return SellerApplicationOut(
        id=application.id,
        status=application.status,
        notes=application.notes,
        documents=[
            DocumentOut(**service.document_public_view(d)) for d in application.documents
        ],
    )
