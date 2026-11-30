"""Seed rich demo catalogue data for local browsing.

Idempotent: safe to re-run. Skips entities that already exist by slug/email.

Run inside Compose:
  docker compose exec api python -m app.demo.seed
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.db import SessionLocal
from app.core.security import hash_password
from app.demo.stock_images import FALLBACK_PHONE, STOCK_BY_SLUG
from app.models.catalogue import Brand, Category, CategoryAttribute
from app.models.enums import (
    AccountStatus,
    ApplicationStatus,
    ConditionType,
    InventoryMovementType,
    ListingStatus,
    PaymentAccountStatus,
    RoleCode,
    SellerProfileStatus,
    SellerType,
    StoreStatus,
)
from app.models.listing import (
    InventoryItem,
    InventoryMovement,
    Listing,
    ListingMedia,
    ListingRevision,
)
from app.models.seller import SellerApplication, SellerPaymentAccount, SellerProfile, Store
from app.models.user import Role, User, UserRole

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("demo.seed")

PASSWORD = "DemoSeller1!"

CATEGORIES = [
    ("Electronics", "electronics", None, [("warranty_months", "Warranty (months)", "NUMBER", False)]),
    ("Mobiles", "mobiles", "electronics", [("storage_gb", "Storage (GB)", "NUMBER", True)]),
    ("Fashion", "fashion", None, [("size", "Size", "TEXT", True)]),
    ("Home & Kitchen", "home-kitchen", None, []),
    ("Books", "books", None, [("language", "Language", "TEXT", False)]),
    ("Vehicles", "vehicles", None, [("year", "Year", "NUMBER", True)]),
    ("Sports", "sports", None, []),
]

BRANDS = [
    ("Samsung", "samsung"),
    ("Xiaomi", "xiaomi"),
    ("Apple", "apple"),
    ("Walton", "walton"),
    ("Aarong", "aarong"),
    ("Yamaha", "yamaha"),
    ("Generic", "generic"),
]

SELLERS = [
    {
        "email": "demo.gadgets@sohoz.local",
        "name": "Rafi Gadgets",
        "seller_type": SellerType.INDIVIDUAL,
        "store_name": "Rafi Gadget Corner",
        "store_slug": "rafi-gadget-corner",
        "legal_name": "Rafi Ahmed",
    },
    {
        "email": "demo.fashion@sohoz.local",
        "name": "Nila Style Co",
        "seller_type": SellerType.BUSINESS,
        "store_name": "Nila Style BD",
        "store_slug": "nila-style-bd",
        "legal_name": "Nila Style Limited",
    },
    {
        "email": "demo.home@sohoz.local",
        "name": "HomeEase Seller",
        "seller_type": SellerType.INDIVIDUAL,
        "store_name": "HomeEase Dhaka",
        "store_slug": "homeease-dhaka",
        "legal_name": "Sabbir Hossain",
    },
]

# (slug, title, category_slug, brand_slug, condition, grade, price, qty, seller_email, description)
LISTINGS = [
    (
        "demo-galaxy-a15-used",
        "Samsung Galaxy A15 128GB — Excellent",
        "mobiles",
        "samsung",
        ConditionType.USED,
        "EXCELLENT",
        "18999.00",
        1,
        "demo.gadgets@sohoz.local",
        "Lightly used Galaxy A15. Battery health strong. Box and charger included. Pickup from Dhanmondi or Pathao.",
    ),
    (
        "demo-redmi-note-13",
        "Xiaomi Redmi Note 13 — Like New",
        "mobiles",
        "xiaomi",
        ConditionType.USED,
        "LIKE_NEW",
        "22490.00",
        2,
        "demo.gadgets@sohoz.local",
        "Barely used Redmi Note 13 with protective case. No scratches. COD available in Dhaka.",
    ),
    (
        "demo-iphone-12-fair",
        "iPhone 12 64GB — Fair condition",
        "mobiles",
        "apple",
        ConditionType.USED,
        "FAIR",
        "32999.00",
        1,
        "demo.gadgets@sohoz.local",
        "Screen has fine hairline marks. Face ID works. Battery around 84%. Honest photos on request.",
    ),
    (
        "demo-walton-fridge-new",
        "Walton WFE-2A5-GDEL-XX Refrigerator (New)",
        "electronics",
        "walton",
        ConditionType.NEW,
        None,
        "45990.00",
        5,
        "demo.gadgets@sohoz.local",
        "Brand-new sealed Walton fridge. Manufacturer warranty. Delivery arranged via courier partners.",
    ),
    (
        "demo-cotton-panjabi",
        "Aarong cotton panjabi — Large",
        "fashion",
        "aarong",
        ConditionType.NEW,
        None,
        "2490.00",
        12,
        "demo.fashion@sohoz.local",
        "Fresh stock cotton panjabi. Soft weave, regular fit. Size L. Ships nationwide.",
    ),
    (
        "demo-saree-jamdani",
        "Handloom Jamdani saree — Good used",
        "fashion",
        "generic",
        ConditionType.USED,
        "GOOD",
        "4500.00",
        1,
        "demo.fashion@sohoz.local",
        "Authentic jamdani, worn twice for weddings. Dry-cleaned. No tears.",
    ),
    (
        "demo-kids-sneakers",
        "Kids sneakers size 30 — New",
        "fashion",
        "generic",
        ConditionType.NEW,
        None,
        "1299.00",
        8,
        "demo.fashion@sohoz.local",
        "Comfortable everyday sneakers for school. Multiple colors; this listing is navy.",
    ),
    (
        "demo-pressure-cooker",
        "Stainless pressure cooker 5L — New",
        "home-kitchen",
        "generic",
        ConditionType.NEW,
        None,
        "2190.00",
        15,
        "demo.home@sohoz.local",
        "Heavy-gauge stainless cooker with safety valve. Ideal for rice and bhuna.",
    ),
    (
        "demo-rice-cooker-used",
        "Walton rice cooker — Excellent used",
        "home-kitchen",
        "walton",
        ConditionType.USED,
        "EXCELLENT",
        "1750.00",
        1,
        "demo.home@sohoz.local",
        "Works perfectly. Inner pot spotless. Selling because upgraded to larger model.",
    ),
    (
        "demo-bangla-novel-set",
        "Humayun Ahmed novel set (5 books)",
        "books",
        "generic",
        ConditionType.USED,
        "GOOD",
        "950.00",
        1,
        "demo.home@sohoz.local",
        "Bengali novels in readable condition. Minor yellowing on edges. Bundle only.",
    ),
    (
        "demo-yamaha-fzs",
        "Yamaha FZS v3 2021 — Excellent",
        "vehicles",
        "yamaha",
        ConditionType.USED,
        "EXCELLENT",
        "245000.00",
        1,
        "demo.home@sohoz.local",
        "Single owner, serviced at authorized center. Papers clear. Test ride in Mirpur.",
    ),
    (
        "demo-earbuds-new",
        "Wireless earbuds — New sealed",
        "electronics",
        "xiaomi",
        ConditionType.NEW,
        None,
        "1890.00",
        20,
        "demo.gadgets@sohoz.local",
        "Sealed pack earbuds with charging case. 6-month seller warranty.",
    ),
]


async def _get_or_create_category(
    db, *, name: str, slug: str, parent_id: str | None, attrs: list
) -> Category:
    existing = await db.scalar(select(Category).where(Category.slug == slug))
    if existing:
        return existing
    depth = 0
    if parent_id:
        parent = await db.get(Category, parent_id)
        depth = (parent.depth + 1) if parent else 1
    category = Category(
        name=name, slug=slug, parent_id=parent_id, depth=depth, is_active=True
    )
    db.add(category)
    await db.flush()
    for code, label, data_type, required in attrs:
        db.add(
            CategoryAttribute(
                category_id=category.id,
                code=code,
                name=label,
                data_type=data_type,
                is_required=required,
                sort_order=0,
            )
        )
    return category


async def _get_or_create_brand(db, *, name: str, slug: str) -> Brand:
    existing = await db.scalar(select(Brand).where(Brand.slug == slug))
    if existing:
        return existing
    brand = Brand(name=name, slug=slug, is_active=True)
    db.add(brand)
    await db.flush()
    return brand


async def _load_seller_bundle(
    db, profile_id: str
) -> tuple[SellerProfile, Store]:
    profile = await db.scalar(
        select(SellerProfile)
        .options(
            selectinload(SellerProfile.store),
            selectinload(SellerProfile.payment_accounts),
        )
        .where(SellerProfile.id == profile_id)
    )
    assert profile is not None and profile.store is not None
    return profile, profile.store


async def _ensure_seller(db, spec: dict) -> tuple[User, SellerProfile, Store]:
    user = await db.scalar(select(User).where(User.email == spec["email"]))
    if user is None:
        user = User(
            email=spec["email"],
            mobile=None,
            full_name=spec["name"],
            password_hash=hash_password(PASSWORD),
            status=AccountStatus.ACTIVE,
        )
        db.add(user)
        await db.flush()
        buyer = await db.scalar(select(Role).where(Role.code == RoleCode.BUYER))
        if buyer:
            db.add(UserRole(user_id=user.id, role_id=buyer.id))
        await db.flush()

    profile = await db.scalar(
        select(SellerProfile).where(SellerProfile.user_id == user.id)
    )
    if profile is None:
        profile = SellerProfile(
            user_id=user.id,
            seller_type=spec["seller_type"],
            status=SellerProfileStatus.APPROVED,
            legal_name=spec["legal_name"],
            cod_only_enabled=False,
        )
        db.add(profile)
        await db.flush()
        db.add(
            SellerApplication(
                seller_profile_id=profile.id,
                status=ApplicationStatus.APPROVED,
                notes="Demo seed auto-approved",
                reviewed_at=datetime.now(UTC),
            )
        )
        seller_role = (
            RoleCode.BUSINESS_SELLER
            if spec["seller_type"] == SellerType.BUSINESS
            else RoleCode.INDIVIDUAL_SELLER
        )
        role = await db.scalar(select(Role).where(Role.code == seller_role))
        if role:
            existing_ur = await db.scalar(
                select(UserRole).where(
                    UserRole.user_id == user.id, UserRole.role_id == role.id
                )
            )
            if existing_ur is None:
                db.add(UserRole(user_id=user.id, role_id=role.id))
        await db.flush()
    else:
        profile.status = SellerProfileStatus.APPROVED
        await db.flush()

    store = await db.scalar(
        select(Store).where(Store.seller_profile_id == profile.id)
    )
    if store is None:
        store = await db.scalar(select(Store).where(Store.slug == spec["store_slug"]))
    if store is None:
        store = Store(
            seller_profile_id=profile.id,
            name=spec["store_name"],
            slug=spec["store_slug"],
            description=f"Demo storefront for {spec['store_name']}",
            status=StoreStatus.ACTIVE,
        )
        db.add(store)
        await db.flush()

    pay = await db.scalar(
        select(SellerPaymentAccount).where(
            SellerPaymentAccount.seller_profile_id == profile.id
        )
    )
    if pay is None:
        db.add(
            SellerPaymentAccount(
                seller_profile_id=profile.id,
                provider="sandbox",
                status=PaymentAccountStatus.SANDBOX,
                credentials_encrypted=None,
                is_sandbox=True,
            )
        )
        await db.flush()

    profile, store = await _load_seller_bundle(db, profile.id)
    return user, profile, store


async def _download_stock_bytes(url: str) -> tuple[bytes, str, str]:
    """Fetch a free stock image. Returns (bytes, content_type, filename_ext)."""
    import httpx

    async with httpx.AsyncClient(
        timeout=60.0,
        follow_redirects=True,
        headers={"User-Agent": "sohoz-demo-seed/1.0"},
    ) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        ctype = (resp.headers.get("content-type") or "image/jpeg").split(";")[0].strip()
        if "png" in ctype:
            ext = "png"
        elif "webp" in ctype:
            ext = "webp"
        else:
            ext = "jpg"
            ctype = "image/jpeg"
        return resp.content, ctype, ext


async def _attach_stock_image(db, listing: Listing, *, force: bool = False) -> bool:
    """Download Unsplash photo and attach as primary media. Returns True if written."""
    url = STOCK_BY_SLUG.get(listing.slug, FALLBACK_PHONE)

    existing_media = (
        await db.scalars(
            select(ListingMedia).where(ListingMedia.listing_id == listing.id)
        )
    ).all()

    if existing_media and not force:
        # Refresh placeholders / missing files with stock photos
        primary = next((m for m in existing_media if m.is_primary), existing_media[0])
        path = Path(settings.media_storage_dir) / primary.storage_key
        looks_placeholder = (
            primary.original_filename in {"demo.png", "placeholder.png"}
            or (
                primary.content_type == "image/png"
                and (not path.exists() or path.stat().st_size < 50_000)
            )
        )
        if not looks_placeholder and path.exists():
            return False
        force = True

    try:
        data, ctype, ext = await _download_stock_bytes(url)
    except Exception:
        logger.exception("Failed to download stock image for %s from %s", listing.slug, url)
        return False

    if force and existing_media:
        for media in existing_media:
            old = Path(settings.media_storage_dir) / media.storage_key
            if old.exists():
                old.unlink(missing_ok=True)
            await db.delete(media)
        await db.flush()

    storage_key = f"listings/{listing.id}/{uuid.uuid4()}_stock.{ext}"
    path = Path(settings.media_storage_dir) / storage_key
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    db.add(
        ListingMedia(
            listing_id=listing.id,
            storage_key=storage_key,
            content_type=ctype,
            original_filename=f"{listing.slug}.{ext}",
            sort_order=0,
            is_primary=True,
        )
    )
    await db.flush()
    logger.info("Attached stock photo for %s (%s bytes)", listing.slug, len(data))
    return True


async def _ensure_listing(
    db,
    *,
    spec: tuple,
    categories: dict[str, Category],
    brands: dict[str, Brand],
    sellers: dict[str, tuple[User, SellerProfile, Store]],
) -> Listing | None:
    (
        slug,
        title,
        category_slug,
        brand_slug,
        condition,
        grade,
        price,
        qty,
        seller_email,
        description,
    ) = spec

    existing = await db.scalar(select(Listing).where(Listing.slug == slug))
    if existing:
        if existing.status != ListingStatus.PUBLISHED:
            existing.status = ListingStatus.PUBLISHED
            existing.published_at = existing.published_at or datetime.now(UTC)
        await _attach_stock_image(db, existing, force=False)
        return existing

    user, profile, store = sellers[seller_email]
    category = categories[category_slug]
    brand = brands[brand_slug]

    listing = Listing(
        store_id=store.id,
        seller_profile_id=profile.id,
        catalogue_product_id=None,
        category_id=category.id,
        brand_id=brand.id,
        title=title,
        slug=slug,
        description=description,
        condition_type=condition,
        condition_grade=grade,
        price=Decimal(price),
        currency="BDT",
        status=ListingStatus.PUBLISHED,
        published_at=datetime.now(UTC),
        moderation_notes="Demo seed",
    )
    db.add(listing)
    await db.flush()

    db.add(
        InventoryItem(
            listing_id=listing.id,
            quantity_on_hand=qty,
            quantity_reserved=0,
        )
    )
    db.add(
        InventoryMovement(
            listing_id=listing.id,
            movement_type=InventoryMovementType.INITIAL,
            quantity_delta=qty,
            reason="Demo seed",
            actor_user_id=user.id,
        )
    )
    db.add(
        ListingRevision(
            listing_id=listing.id,
            from_status=None,
            to_status=ListingStatus.PUBLISHED,
            actor_user_id=user.id,
            reason="Demo seed published",
        )
    )

    await _attach_stock_image(db, listing, force=True)
    await db.flush()
    return listing


async def _refresh_orphan_stock_listings(db) -> None:
    """Attach stock photos to known leftover listings not in LISTINGS."""
    for slug in STOCK_BY_SLUG:
        if any(spec[0] == slug for spec in LISTINGS):
            continue
        listing = await db.scalar(select(Listing).where(Listing.slug == slug))
        if listing is not None:
            await _attach_stock_image(db, listing, force=True)


async def _reindex_live_api() -> int:
    """Reindex inside the running API process (memory search is per-process)."""
    import httpx

    from app.core.config import settings as cfg

    base = "http://127.0.0.1:8000"
    async with httpx.AsyncClient(base_url=base, timeout=30.0) as client:
        login = await client.post(
            "/api/auth/login",
            json={
                "identifier": cfg.bootstrap_admin_email,
                "password": cfg.bootstrap_admin_password,
            },
        )
        login.raise_for_status()
        resp = await client.post("/api/admin/search/reindex")
        resp.raise_for_status()
        return int(resp.json().get("indexed", 0))


async def seed() -> None:
    async with SessionLocal() as db:
        categories: dict[str, Category] = {}
        # parents first
        for name, slug, parent_slug, attrs in CATEGORIES:
            parent_id = categories[parent_slug].id if parent_slug else None
            categories[slug] = await _get_or_create_category(
                db, name=name, slug=slug, parent_id=parent_id, attrs=attrs
            )

        brands: dict[str, Brand] = {}
        for name, slug in BRANDS:
            brands[slug] = await _get_or_create_brand(db, name=name, slug=slug)

        sellers: dict[str, tuple[User, SellerProfile, Store]] = {}
        for spec in SELLERS:
            sellers[spec["email"]] = await _ensure_seller(db, spec)

        created = 0
        for spec in LISTINGS:
            before = await db.scalar(select(Listing).where(Listing.slug == spec[0]))
            listing = await _ensure_listing(
                db, spec=spec, categories=categories, brands=brands, sellers=sellers
            )
            if before is None and listing is not None:
                created += 1

        await _refresh_orphan_stock_listings(db)
        await db.commit()

    count = await _reindex_live_api()

    logger.info(
        "Demo seed complete. new_listings=%s search_indexed=%s demo_password=%s",
        created,
        count,
        PASSWORD,
    )
    logger.info(
        "Demo sellers: %s",
        ", ".join(s["email"] for s in SELLERS),
    )


if __name__ == "__main__":
    asyncio.run(seed())
