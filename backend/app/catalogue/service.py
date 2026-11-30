from __future__ import annotations

import re
from datetime import date
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.models.catalogue import (
    Brand,
    CatalogueProduct,
    Category,
    CategoryAttribute,
    CommissionPlan,
)


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:120] or "item"


class CatalogueService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_category(
        self, *, name: str, parent_id: str | None, is_active: bool = True
    ) -> Category:
        depth = 0
        if parent_id:
            parent = await self.db.get(Category, parent_id)
            if parent is None:
                raise HTTPException(status.HTTP_404_NOT_FOUND, "Parent category not found")
            depth = parent.depth + 1
        slug = _slugify(name)
        if await self.db.scalar(select(Category).where(Category.slug == slug)):
            slug = f"{slug}-{depth}"
        category = Category(
            name=name, slug=slug, parent_id=parent_id, depth=depth, is_active=is_active
        )
        self.db.add(category)
        await self.db.commit()
        await self.db.refresh(category)
        return category

    async def list_categories(self, *, active_only: bool = True) -> list[Category]:
        stmt = select(Category).options(selectinload(Category.attributes))
        if active_only:
            stmt = stmt.where(Category.is_active.is_(True))
        stmt = stmt.order_by(Category.depth, Category.name)
        return list(await self.db.scalars(stmt))

    async def create_brand(self, *, name: str) -> Brand:
        slug = _slugify(name)
        if await self.db.scalar(select(Brand).where(Brand.slug == slug)):
            raise HTTPException(status.HTTP_409_CONFLICT, "Brand slug exists")
        brand = Brand(name=name, slug=slug, is_active=True)
        self.db.add(brand)
        await self.db.commit()
        await self.db.refresh(brand)
        return brand

    async def list_brands(self, *, active_only: bool = True) -> list[Brand]:
        stmt = select(Brand)
        if active_only:
            stmt = stmt.where(Brand.is_active.is_(True))
        return list(await self.db.scalars(stmt.order_by(Brand.name)))

    async def add_attribute(
        self,
        category_id: str,
        *,
        code: str,
        name: str,
        data_type: str,
        is_required: bool,
        sort_order: int,
    ) -> CategoryAttribute:
        category = await self.db.get(Category, category_id)
        if category is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found")
        attr = CategoryAttribute(
            category_id=category_id,
            code=code,
            name=name,
            data_type=data_type,
            is_required=is_required,
            sort_order=sort_order,
        )
        self.db.add(attr)
        await self.db.commit()
        await self.db.refresh(attr)
        return attr

    async def create_commission_plan(
        self,
        *,
        name: str,
        rate_percent: Decimal,
        category_id: str | None,
        seller_type: str | None,
        effective_from: date,
        effective_to: date | None,
    ) -> CommissionPlan:
        plan = CommissionPlan(
            name=name,
            rate_percent=rate_percent,
            category_id=category_id,
            seller_type=seller_type,
            effective_from=effective_from,
            effective_to=effective_to,
            is_active=True,
        )
        self.db.add(plan)
        await self.db.commit()
        await self.db.refresh(plan)
        return plan

    async def list_commission_plans(self) -> list[CommissionPlan]:
        return list(
            await self.db.scalars(
                select(CommissionPlan).order_by(CommissionPlan.effective_from.desc())
            )
        )

    async def ensure_default_commission_plan(self) -> None:
        existing = await self.db.scalar(select(CommissionPlan).limit(1))
        if existing:
            return
        self.db.add(
            CommissionPlan(
                name="Standard",
                rate_percent=Decimal(settings.default_commission_rate_percent),
                category_id=None,
                seller_type=None,
                effective_from=date.today(),
                effective_to=None,
                is_active=True,
            )
        )
        await self.db.commit()

    async def create_catalogue_product(
        self,
        *,
        name: str,
        category_id: str,
        brand_id: str | None,
        description: str | None,
    ) -> CatalogueProduct:
        if await self.db.get(Category, category_id) is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found")
        slug = _slugify(name)
        if await self.db.scalar(select(CatalogueProduct).where(CatalogueProduct.slug == slug)):
            raise HTTPException(status.HTTP_409_CONFLICT, "Product slug exists")
        product = CatalogueProduct(
            name=name,
            slug=slug,
            category_id=category_id,
            brand_id=brand_id,
            description=description,
            is_active=True,
        )
        self.db.add(product)
        await self.db.commit()
        await self.db.refresh(product)
        return product
