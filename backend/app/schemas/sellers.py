from pydantic import BaseModel, Field

from app.models.enums import SellerType


class SellerApplicationCreate(BaseModel):
    seller_type: SellerType
    legal_name: str = Field(min_length=2)
    business_type: str | None = None
    trade_licence: str | None = None
    tax_id: str | None = None
    notes: str | None = None


class DocumentOut(BaseModel):
    id: str
    doc_type: str
    original_filename: str
    content_type: str
    signed_url: str


class SellerApplicationOut(BaseModel):
    id: str
    status: str
    notes: str | None
    documents: list[DocumentOut] = []

    model_config = {"from_attributes": True}


class StoreCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    description: str | None = None


class StoreOut(BaseModel):
    id: str
    name: str
    slug: str
    description: str | None
    status: str

    model_config = {"from_attributes": True}


class PaymentAccountCreate(BaseModel):
    provider: str = Field(min_length=2, max_length=64)
    credentials_json: str | None = None
    use_sandbox: bool = True


class PaymentAccountOut(BaseModel):
    id: str
    provider: str
    status: str
    is_sandbox: bool

    model_config = {"from_attributes": True}


class SellerProfileOut(BaseModel):
    id: str
    seller_type: str
    status: str
    legal_name: str | None
    cod_only_enabled: bool
    store: StoreOut | None = None
    payment_accounts: list[PaymentAccountOut] = []
    applications: list[SellerApplicationOut] = []

    model_config = {"from_attributes": True}


class ReviewApplicationRequest(BaseModel):
    action: str
    reason: str | None = None
