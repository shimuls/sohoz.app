from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=128)
    parent_id: str | None = None
    is_active: bool = True


class CategoryAttributeCreate(BaseModel):
    code: str = Field(min_length=1, max_length=64)
    name: str
    data_type: str = "TEXT"
    is_required: bool = False
    sort_order: int = 0


class CategoryAttributeOut(BaseModel):
    id: str
    code: str
    name: str
    data_type: str
    is_required: bool
    sort_order: int

    model_config = {"from_attributes": True}


class CategoryOut(BaseModel):
    id: str
    name: str
    slug: str
    parent_id: str | None
    depth: int
    is_active: bool
    attributes: list[CategoryAttributeOut] = []

    model_config = {"from_attributes": True}


class BrandCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)


class BrandOut(BaseModel):
    id: str
    name: str
    slug: str
    is_active: bool

    model_config = {"from_attributes": True}


class CommissionPlanCreate(BaseModel):
    name: str
    rate_percent: Decimal = Field(max_digits=5, decimal_places=2)
    category_id: str | None = None
    seller_type: str | None = None
    effective_from: date
    effective_to: date | None = None


class CommissionPlanOut(BaseModel):
    id: str
    name: str
    rate_percent: Decimal
    category_id: str | None
    seller_type: str | None
    effective_from: date
    effective_to: date | None
    is_active: bool

    model_config = {"from_attributes": True}


class CatalogueProductCreate(BaseModel):
    name: str
    category_id: str
    brand_id: str | None = None
    description: str | None = None


class CatalogueProductOut(BaseModel):
    id: str
    name: str
    slug: str
    category_id: str
    brand_id: str | None
    description: str | None
    is_active: bool

    model_config = {"from_attributes": True}
