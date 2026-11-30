from __future__ import annotations

import re
from datetime import UTC, datetime
from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.catalogue import Category, CategoryAttribute
from app.models.enums import (
    ConditionType,
    InventoryMovementType,
    ListingStatus,
    PaymentAccountStatus,
    SellerProfileStatus,
    StoreStatus,
)
from app.models.listing import (
    InventoryItem,
    InventoryMovement,
    Listing,
    ListingAttributeValue,
    ListingMedia,
    ListingRevision,
)
from app.models.seller import SellerProfile, Store
from app.models.user import User
from app.listing.media import media_public_url, store_listing_media
from app.search.factory import get_search_port
from app.search.port import SearchDocument


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:180] or "listing"


def _money(value: Decimal | str | float) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    ListingStatus.DRAFT: {ListingStatus.SUBMITTED, ListingStatus.ARCHIVED},
    ListingStatus.SUBMITTED: {ListingStatus.UNDER_MODERATION, ListingStatus.DRAFT},
    ListingStatus.UNDER_MODERATION: {
        ListingStatus.PUBLISHED,
        ListingStatus.REJECTED,
        ListingStatus.DRAFT,
    },
    ListingStatus.REJECTED: {ListingStatus.DRAFT, ListingStatus.ARCHIVED},
    ListingStatus.PUBLISHED: {
        ListingStatus.PAUSED,
        ListingStatus.SOLD_OUT,
        ListingStatus.EXPIRED,
        ListingStatus.ARCHIVED,
    },
    ListingStatus.PAUSED: {ListingStatus.PUBLISHED, ListingStatus.ARCHIVED},
    ListingStatus.SOLD_OUT: {ListingStatus.PUBLISHED, ListingStatus.ARCHIVED},
    ListingStatus.EXPIRED: {ListingStatus.DRAFT, ListingStatus.ARCHIVED},
    ListingStatus.ARCHIVED: set(),
}


class ListingService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.search = get_search_port()

    async def _seller_context(self, user: User) -> tuple[SellerProfile, Store]:
        profile = await self.db.scalar(
            select(SellerProfile)
            .options(
                selectinload(SellerProfile.store),
                selectinload(SellerProfile.payment_accounts),
            )
            .where(SellerProfile.user_id == user.id)
        )
        if profile is None or profile.status != SellerProfileStatus.APPROVED:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Approved seller required")
        if profile.store is None or profile.store.status != StoreStatus.ACTIVE:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Active store required")
        return profile, profile.store

    def _can_publish(self, profile: SellerProfile) -> bool:
        if profile.cod_only_enabled:
            return True
        return any(
            a.status in {PaymentAccountStatus.ACTIVE, PaymentAccountStatus.SANDBOX}
            for a in profile.payment_accounts
        )

    async def _get_listing(self, listing_id: str) -> Listing:
        listing = await self.db.scalar(
            select(Listing)
            .options(
                selectinload(Listing.media),
                selectinload(Listing.attribute_values),
                selectinload(Listing.inventory),
                selectinload(Listing.store),
                selectinload(Listing.seller_profile).selectinload(SellerProfile.payment_accounts),
            )
            .where(Listing.id == listing_id)
        )
        if listing is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found")
        return listing

    async def create_listing(
        self,
        user: User,
        *,
        title: str,
        description: str,
        category_id: str,
        brand_id: str | None,
        catalogue_product_id: str | None,
        condition_type: ConditionType,
        condition_grade: str | None,
        price: Decimal,
        quantity: int,
        age_text: str | None = None,
        usage_history: str | None = None,
        functional_status: str | None = None,
        defects: str | None = None,
        included_accessories: str | None = None,
        warranty_info: str | None = None,
        attributes: dict[str, str] | None = None,
    ) -> Listing:
        profile, store = await self._seller_context(user)
        category = await self.db.get(Category, category_id)
        if category is None or not category.is_active:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid category")
        if quantity < 0:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Quantity cannot be negative")
        money = _money(price)
        if money <= 0:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Price must be positive")
        if condition_type == ConditionType.USED and not condition_grade:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Used listings require condition_grade")
        if condition_type == ConditionType.NEW and catalogue_product_id is None:
            # optional shared product — allowed without for MVP uniqueness of seller offer
            pass

        slug = _slugify(title)
        if await self.db.scalar(select(Listing).where(Listing.slug == slug)):
            slug = f"{slug}-{uuid_short()}"

        listing = Listing(
            store_id=store.id,
            seller_profile_id=profile.id,
            catalogue_product_id=catalogue_product_id,
            category_id=category_id,
            brand_id=brand_id,
            title=title,
            slug=slug,
            description=description,
            condition_type=condition_type,
            condition_grade=condition_grade,
            age_text=age_text,
            usage_history=usage_history,
            functional_status=functional_status,
            defects=defects,
            included_accessories=included_accessories,
            warranty_info=warranty_info,
            price=money,
            currency="BDT",
            status=ListingStatus.DRAFT,
        )
        self.db.add(listing)
        await self.db.flush()

        await self._set_attributes(listing, attributes or {})
        inv = InventoryItem(
            listing_id=listing.id,
            quantity_on_hand=quantity,
            quantity_reserved=0,
        )
        self.db.add(inv)
        self.db.add(
            InventoryMovement(
                listing_id=listing.id,
                movement_type=InventoryMovementType.INITIAL,
                quantity_delta=quantity,
                reason="Initial stock",
                actor_user_id=user.id,
            )
        )
        self.db.add(
            ListingRevision(
                listing_id=listing.id,
                from_status=None,
                to_status=ListingStatus.DRAFT,
                actor_user_id=user.id,
                reason="Created",
            )
        )
        await self.db.commit()
        return await self._get_listing(listing.id)

    async def _set_attributes(self, listing: Listing, values: dict[str, str]) -> None:
        attrs = list(
            await self.db.scalars(
                select(CategoryAttribute).where(
                    CategoryAttribute.category_id == listing.category_id
                )
            )
        )
        by_code = {a.code: a for a in attrs}
        for code, attr in by_code.items():
            if attr.is_required and code not in values:
                raise HTTPException(
                    status.HTTP_400_BAD_REQUEST, f"Missing required attribute: {code}"
                )
        for code, value in values.items():
            attr = by_code.get(code)
            if attr is None:
                raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Unknown attribute: {code}")
            self.db.add(
                ListingAttributeValue(
                    listing_id=listing.id, attribute_id=attr.id, value=value
                )
            )

    async def add_media(
        self, user: User, listing_id: str, upload: UploadFile, *, is_primary: bool = False
    ) -> ListingMedia:
        listing = await self._get_listing(listing_id)
        if listing.seller_profile.user_id != user.id:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Not your listing")
        if listing.status not in {
            ListingStatus.DRAFT,
            ListingStatus.REJECTED,
            ListingStatus.PAUSED,
        }:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cannot add media in this status")

        storage_key, content_type, original = await store_listing_media(
            upload, listing_id=listing.id
        )
        if is_primary or not listing.media:
            for m in listing.media:
                m.is_primary = False
            is_primary = True
        media = ListingMedia(
            listing_id=listing.id,
            storage_key=storage_key,
            content_type=content_type,
            original_filename=original,
            sort_order=len(listing.media),
            is_primary=is_primary,
        )
        self.db.add(media)
        await self.db.commit()
        await self.db.refresh(media)
        return media

    async def adjust_inventory(
        self, user: User, listing_id: str, *, delta: int, reason: str | None
    ) -> InventoryItem:
        listing = await self._get_listing(listing_id)
        if listing.seller_profile.user_id != user.id:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Not your listing")
        inv = listing.inventory
        if inv is None:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Inventory missing")
        new_qty = inv.quantity_on_hand + delta
        if new_qty < inv.quantity_reserved:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Stock below reserved quantity")
        inv.quantity_on_hand = new_qty
        self.db.add(
            InventoryMovement(
                listing_id=listing.id,
                movement_type=InventoryMovementType.ADJUST,
                quantity_delta=delta,
                reason=reason,
                actor_user_id=user.id,
            )
        )
        if listing.status == ListingStatus.PUBLISHED and inv.quantity_available <= 0:
            await self._transition(
                listing, ListingStatus.SOLD_OUT, actor=user, reason="Stock depleted"
            )
        elif listing.status == ListingStatus.SOLD_OUT and inv.quantity_available > 0:
            await self._transition(
                listing, ListingStatus.PUBLISHED, actor=user, reason="Stock replenished"
            )
        await self.db.commit()
        await self._sync_search(listing.id)
        return (await self._get_listing(listing.id)).inventory  # type: ignore[return-value]

    async def transition(
        self,
        listing_id: str,
        *,
        to_status: ListingStatus,
        actor: User,
        reason: str | None = None,
        as_moderator: bool = False,
    ) -> Listing:
        listing = await self._get_listing(listing_id)
        if not as_moderator and listing.seller_profile.user_id != actor.id:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Not your listing")
        await self._transition(listing, to_status, actor=actor, reason=reason)
        await self.db.commit()
        await self._sync_search(listing.id)
        return await self._get_listing(listing.id)

    async def _transition(
        self,
        listing: Listing,
        to_status: ListingStatus,
        *,
        actor: User,
        reason: str | None,
    ) -> None:
        current = ListingStatus(listing.status)
        allowed = ALLOWED_TRANSITIONS.get(current, set())
        if to_status not in allowed:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                f"Cannot transition {current} -> {to_status}",
            )

        if to_status == ListingStatus.SUBMITTED:
            if not listing.media:
                raise HTTPException(status.HTTP_400_BAD_REQUEST, "At least one image required")
            # auto-enter moderation queue
            self.db.add(
                ListingRevision(
                    listing_id=listing.id,
                    from_status=listing.status,
                    to_status=ListingStatus.SUBMITTED,
                    actor_user_id=actor.id,
                    reason=reason,
                )
            )
            listing.status = ListingStatus.SUBMITTED
            self.db.add(
                ListingRevision(
                    listing_id=listing.id,
                    from_status=ListingStatus.SUBMITTED,
                    to_status=ListingStatus.UNDER_MODERATION,
                    actor_user_id=actor.id,
                    reason="Queued for moderation",
                )
            )
            listing.status = ListingStatus.UNDER_MODERATION
            return

        if to_status == ListingStatus.PUBLISHED:
            profile = listing.seller_profile
            if profile.status != SellerProfileStatus.APPROVED:
                raise HTTPException(status.HTTP_403_FORBIDDEN, "Seller not approved")
            if not self._can_publish(profile):
                raise HTTPException(
                    status.HTTP_403_FORBIDDEN,
                    "Active payment account, sandbox account, or COD-only required",
                )
            if not listing.media:
                raise HTTPException(status.HTTP_400_BAD_REQUEST, "Image required to publish")
            inv = listing.inventory
            if inv is None or inv.quantity_available <= 0:
                raise HTTPException(status.HTTP_400_BAD_REQUEST, "Available stock required")
            listing.published_at = datetime.now(UTC)

        self.db.add(
            ListingRevision(
                listing_id=listing.id,
                from_status=listing.status,
                to_status=to_status,
                actor_user_id=actor.id,
                reason=reason,
            )
        )
        listing.status = to_status
        if to_status == ListingStatus.REJECTED:
            listing.moderation_notes = reason

    async def _to_search_doc(self, listing: Listing) -> SearchDocument:
        qty = listing.inventory.quantity_available if listing.inventory else 0
        return SearchDocument(
            listing_id=listing.id,
            title=listing.title,
            description=listing.description,
            category_id=listing.category_id,
            brand_id=listing.brand_id,
            store_id=listing.store_id,
            condition_type=listing.condition_type,
            price=listing.price,
            currency=listing.currency,
            status=listing.status,
            quantity_available=qty,
            slug=listing.slug,
        )

    async def _sync_search(self, listing_id: str) -> None:
        listing = await self._get_listing(listing_id)
        doc = await self._to_search_doc(listing)
        if listing.status == ListingStatus.PUBLISHED and doc.quantity_available > 0:
            await self.search.index(doc)
        else:
            await self.search.delete(listing_id)

    async def reindex_all(self) -> int:
        listings = list(
            await self.db.scalars(
                select(Listing).options(selectinload(Listing.inventory))
            )
        )
        docs = []
        for listing in listings:
            docs.append(await self._to_search_doc(listing))
        return await self.search.reindex(docs)

    async def list_mine(self, user: User) -> list[Listing]:
        profile, _ = await self._seller_context(user)
        rows = await self.db.scalars(
            select(Listing)
            .options(
                selectinload(Listing.media),
                selectinload(Listing.inventory),
            )
            .where(Listing.seller_profile_id == profile.id)
            .order_by(Listing.created_at.desc())
        )
        return list(rows)

    async def list_moderation_queue(self) -> list[Listing]:
        rows = await self.db.scalars(
            select(Listing)
            .options(selectinload(Listing.media), selectinload(Listing.inventory))
            .where(Listing.status == ListingStatus.UNDER_MODERATION)
            .order_by(Listing.created_at.asc())
        )
        return list(rows)

    async def get_public(self, listing_id: str) -> Listing:
        listing = await self._get_listing(listing_id)
        if listing.status != ListingStatus.PUBLISHED:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found")
        return listing

    async def get_by_ids(self, ids: list[str]) -> list[Listing]:
        if not ids:
            return []
        rows = await self.db.scalars(
            select(Listing)
            .options(
                selectinload(Listing.media),
                selectinload(Listing.inventory),
                selectinload(Listing.store),
            )
            .where(Listing.id.in_(ids))
        )
        by_id = {r.id: r for r in rows}
        return [by_id[i] for i in ids if i in by_id]

    @staticmethod
    def serialize_media(media: ListingMedia) -> dict:
        return {
            "id": media.id,
            "url": media_public_url(media.storage_key),
            "content_type": media.content_type,
            "sort_order": media.sort_order,
            "is_primary": media.is_primary,
        }


def uuid_short() -> str:
    import uuid

    return uuid.uuid4().hex[:8]
