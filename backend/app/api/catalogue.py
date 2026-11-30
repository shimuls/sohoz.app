from typing import Annotated
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends

from app.api.deps import CurrentUser, DbSession, require_roles
from app.catalogue.service import CatalogueService
from app.models.enums import RoleCode
from app.models.user import User
from app.schemas.catalogue import (
    BrandCreate,
    BrandOut,
    CatalogueProductCreate,
    CatalogueProductOut,
    CategoryAttributeCreate,
    CategoryAttributeOut,
    CategoryCreate,
    CategoryOut,
    CommissionPlanCreate,
    CommissionPlanOut,
)

router = APIRouter(prefix="/catalogue", tags=["catalogue"])

CatalogueAdmin = Annotated[
    User,
    Depends(
        require_roles(
            RoleCode.CATALOGUE_MANAGER,
            RoleCode.ADMIN,
            RoleCode.SUPER_ADMIN,
        )
    ),
]


@router.get("/categories", response_model=list[CategoryOut])
async def list_categories(db: DbSession) -> list[CategoryOut]:
    service = CatalogueService(db)
    return [CategoryOut.model_validate(c) for c in await service.list_categories()]


@router.post("/categories", response_model=CategoryOut)
async def create_category(
    payload: CategoryCreate, admin: CatalogueAdmin, db: DbSession
) -> CategoryOut:
    _ = admin
    service = CatalogueService(db)
    category = await service.create_category(
        name=payload.name, parent_id=payload.parent_id, is_active=payload.is_active
    )
    return CategoryOut.model_validate(category)


@router.post("/categories/{category_id}/attributes", response_model=CategoryAttributeOut)
async def add_attribute(
    category_id: str,
    payload: CategoryAttributeCreate,
    admin: CatalogueAdmin,
    db: DbSession,
) -> CategoryAttributeOut:
    _ = admin
    service = CatalogueService(db)
    attr = await service.add_attribute(
        category_id,
        code=payload.code,
        name=payload.name,
        data_type=payload.data_type,
        is_required=payload.is_required,
        sort_order=payload.sort_order,
    )
    return CategoryAttributeOut.model_validate(attr)


@router.get("/brands", response_model=list[BrandOut])
async def list_brands(db: DbSession) -> list[BrandOut]:
    service = CatalogueService(db)
    return [BrandOut.model_validate(b) for b in await service.list_brands()]


@router.post("/brands", response_model=BrandOut)
async def create_brand(
    payload: BrandCreate, admin: CatalogueAdmin, db: DbSession
) -> BrandOut:
    _ = admin
    service = CatalogueService(db)
    return BrandOut.model_validate(await service.create_brand(name=payload.name))


@router.get("/commission-plans", response_model=list[CommissionPlanOut])
async def list_plans(admin: CatalogueAdmin, db: DbSession) -> list[CommissionPlanOut]:
    _ = admin
    service = CatalogueService(db)
    return [CommissionPlanOut.model_validate(p) for p in await service.list_commission_plans()]


@router.post("/commission-plans", response_model=CommissionPlanOut)
async def create_plan(
    payload: CommissionPlanCreate, admin: CatalogueAdmin, db: DbSession
) -> CommissionPlanOut:
    _ = admin
    service = CatalogueService(db)
    plan = await service.create_commission_plan(
        name=payload.name,
        rate_percent=payload.rate_percent,
        category_id=payload.category_id,
        seller_type=payload.seller_type,
        effective_from=payload.effective_from,
        effective_to=payload.effective_to,
    )
    return CommissionPlanOut.model_validate(plan)


@router.post("/products", response_model=CatalogueProductOut)
async def create_product(
    payload: CatalogueProductCreate, admin: CatalogueAdmin, db: DbSession
) -> CatalogueProductOut:
    _ = admin
    service = CatalogueService(db)
    product = await service.create_catalogue_product(
        name=payload.name,
        category_id=payload.category_id,
        brand_id=payload.brand_id,
        description=payload.description,
    )
    return CatalogueProductOut.model_validate(product)
