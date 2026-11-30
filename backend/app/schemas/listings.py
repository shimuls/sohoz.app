from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.enums import ConditionType, ListingStatus


class ListingCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=10)
    category_id: str
    brand_id: str | None = None
    catalogue_product_id: str | None = None
    condition_type: ConditionType
    condition_grade: str | None = None
    price: Decimal = Field(max_digits=19, decimal_places=2)
    quantity: int = Field(ge=0)
    age_text: str | None = None
    usage_history: str | None = None
    functional_status: str | None = None
    defects: str | None = None
    included_accessories: str | None = None
    warranty_info: str | None = None
    attributes: dict[str, str] = {}


class MediaOut(BaseModel):
    id: str
    url: str
    content_type: str
    sort_order: int
    is_primary: bool


class InventoryOut(BaseModel):
    quantity_on_hand: int
    quantity_reserved: int
    quantity_available: int


class ListingOut(BaseModel):
    id: str
    title: str
    slug: str
    description: str
    category_id: str
    brand_id: str | None
    store_id: str
    condition_type: str
    condition_grade: str | None
    price: Decimal
    currency: str
    status: str
    media: list[MediaOut] = []
    inventory: InventoryOut | None = None

    model_config = {"from_attributes": True}


class ListingTransitionRequest(BaseModel):
    to_status: ListingStatus
    reason: str | None = None


class InventoryAdjustRequest(BaseModel):
    delta: int
    reason: str | None = None


class SearchResponse(BaseModel):
    items: list[ListingOut]
    total: int
    page: int
    page_size: int
    backend: str
