from fastapi import APIRouter, File, Form, UploadFile

from app.api.deps import CurrentUser, DbSession
from app.schemas.sellers import (
    DocumentOut,
    PaymentAccountCreate,
    PaymentAccountOut,
    SellerApplicationCreate,
    SellerApplicationOut,
    SellerProfileOut,
    StoreCreate,
    StoreOut,
)
from app.seller.service import SellerService

router = APIRouter(prefix="/seller", tags=["seller"])


def _application_out(service: SellerService, application) -> SellerApplicationOut:
    return SellerApplicationOut(
        id=application.id,
        status=application.status,
        notes=application.notes,
        documents=[
            DocumentOut(**service.document_public_view(doc)) for doc in application.documents
        ],
    )


@router.get("/me", response_model=SellerProfileOut | None)
async def seller_me(user: CurrentUser, db: DbSession) -> SellerProfileOut | None:
    service = SellerService(db)
    profile = await service.get_profile_for_user(user.id)
    if profile is None:
        return None
    return SellerProfileOut(
        id=profile.id,
        seller_type=profile.seller_type,
        status=profile.status,
        legal_name=profile.legal_name,
        cod_only_enabled=profile.cod_only_enabled,
        store=StoreOut.model_validate(profile.store) if profile.store else None,
        payment_accounts=[
            PaymentAccountOut.model_validate(a) for a in profile.payment_accounts
        ],
        applications=[_application_out(service, a) for a in profile.applications],
    )


@router.post("/applications", response_model=SellerApplicationOut)
async def submit_application(
    payload: SellerApplicationCreate, user: CurrentUser, db: DbSession
) -> SellerApplicationOut:
    service = SellerService(db)
    application = await service.submit_application(
        user,
        seller_type=payload.seller_type,
        legal_name=payload.legal_name,
        business_type=payload.business_type,
        trade_licence=payload.trade_licence,
        tax_id=payload.tax_id,
        notes=payload.notes,
    )
    return _application_out(service, application)


@router.post("/applications/{application_id}/documents", response_model=DocumentOut)
async def upload_document(
    application_id: str,
    user: CurrentUser,
    db: DbSession,
    doc_type: str = Form(...),
    file: UploadFile = File(...),
) -> DocumentOut:
    service = SellerService(db)
    document = await service.add_document(
        user, application_id, doc_type=doc_type, upload=file
    )
    return DocumentOut(**service.document_public_view(document))


@router.post("/store", response_model=StoreOut)
async def create_store(
    payload: StoreCreate, user: CurrentUser, db: DbSession
) -> StoreOut:
    service = SellerService(db)
    store = await service.create_store(user, name=payload.name, description=payload.description)
    return StoreOut.model_validate(store)


@router.post("/payment-accounts", response_model=PaymentAccountOut)
async def register_payment_account(
    payload: PaymentAccountCreate, user: CurrentUser, db: DbSession
) -> PaymentAccountOut:
    service = SellerService(db)
    account = await service.register_payment_account(
        user,
        provider=payload.provider,
        credentials_json=payload.credentials_json,
        use_sandbox=payload.use_sandbox,
    )
    return PaymentAccountOut.model_validate(account)
