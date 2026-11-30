from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile

from app.api.deps import CurrentUser, DbSession, require_roles
from app.listing.service import ListingService
from app.models.enums import ListingStatus, RoleCode
from app.models.user import User
from app.schemas.listings import (
    InventoryAdjustRequest,
    InventoryOut,
    ListingCreate,
    ListingOut,
    ListingTransitionRequest,
    MediaOut,
    SearchResponse,
)
from app.search.factory import get_search_port
from app.search.port import SearchQuery

router = APIRouter(tags=["listings"])

Moderator = Annotated[
    User,
    Depends(
        require_roles(
            RoleCode.CATALOGUE_MANAGER,
            RoleCode.ADMIN,
            RoleCode.SUPER_ADMIN,
            RoleCode.COMPLIANCE_OPERATOR,
        )
    ),
]


def _listing_out(service: ListingService, listing) -> ListingOut:
    inv = listing.inventory
    return ListingOut(
        id=listing.id,
        title=listing.title,
        slug=listing.slug,
        description=listing.description,
        category_id=listing.category_id,
        brand_id=listing.brand_id,
        store_id=listing.store_id,
        condition_type=listing.condition_type,
        condition_grade=listing.condition_grade,
        price=listing.price,
        currency=listing.currency,
        status=listing.status,
        media=[MediaOut(**service.serialize_media(m)) for m in listing.media],
        inventory=(
            InventoryOut(
                quantity_on_hand=inv.quantity_on_hand,
                quantity_reserved=inv.quantity_reserved,
                quantity_available=inv.quantity_available,
            )
            if inv
            else None
        ),
    )


@router.post("/seller/listings", response_model=ListingOut)
async def create_listing(
    payload: ListingCreate, user: CurrentUser, db: DbSession
) -> ListingOut:
    service = ListingService(db)
    listing = await service.create_listing(
        user,
        title=payload.title,
        description=payload.description,
        category_id=payload.category_id,
        brand_id=payload.brand_id,
        catalogue_product_id=payload.catalogue_product_id,
        condition_type=payload.condition_type,
        condition_grade=payload.condition_grade,
        price=payload.price,
        quantity=payload.quantity,
        age_text=payload.age_text,
        usage_history=payload.usage_history,
        functional_status=payload.functional_status,
        defects=payload.defects,
        included_accessories=payload.included_accessories,
        warranty_info=payload.warranty_info,
        attributes=payload.attributes,
    )
    return _listing_out(service, listing)


@router.get("/seller/listings", response_model=list[ListingOut])
async def my_listings(user: CurrentUser, db: DbSession) -> list[ListingOut]:
    service = ListingService(db)
    return [_listing_out(service, l) for l in await service.list_mine(user)]


@router.post("/seller/listings/{listing_id}/media", response_model=MediaOut)
async def upload_media(
    listing_id: str,
    user: CurrentUser,
    db: DbSession,
    file: UploadFile = File(...),
    is_primary: bool = Form(False),
) -> MediaOut:
    service = ListingService(db)
    media = await service.add_media(user, listing_id, file, is_primary=is_primary)
    return MediaOut(**service.serialize_media(media))


@router.post("/seller/listings/{listing_id}/transition", response_model=ListingOut)
async def seller_transition(
    listing_id: str,
    payload: ListingTransitionRequest,
    user: CurrentUser,
    db: DbSession,
) -> ListingOut:
    service = ListingService(db)
    # Sellers may submit/pause/archive; publish goes through moderation
    if payload.to_status == ListingStatus.PUBLISHED:
        from fastapi import HTTPException, status as http_status

        raise HTTPException(
            http_status.HTTP_403_FORBIDDEN,
            "Sellers cannot publish directly; submit for moderation",
        )
    listing = await service.transition(
        listing_id,
        to_status=payload.to_status,
        actor=user,
        reason=payload.reason,
        as_moderator=False,
    )
    return _listing_out(service, listing)


@router.post("/seller/listings/{listing_id}/inventory", response_model=InventoryOut)
async def adjust_inventory(
    listing_id: str,
    payload: InventoryAdjustRequest,
    user: CurrentUser,
    db: DbSession,
) -> InventoryOut:
    service = ListingService(db)
    inv = await service.adjust_inventory(
        user, listing_id, delta=payload.delta, reason=payload.reason
    )
    return InventoryOut(
        quantity_on_hand=inv.quantity_on_hand,
        quantity_reserved=inv.quantity_reserved,
        quantity_available=inv.quantity_available,
    )


@router.get("/admin/listings/moderation", response_model=list[ListingOut])
async def moderation_queue(admin: Moderator, db: DbSession) -> list[ListingOut]:
    _ = admin
    service = ListingService(db)
    return [_listing_out(service, l) for l in await service.list_moderation_queue()]


@router.post("/admin/listings/{listing_id}/transition", response_model=ListingOut)
async def moderate_listing(
    listing_id: str,
    payload: ListingTransitionRequest,
    admin: Moderator,
    db: DbSession,
) -> ListingOut:
    service = ListingService(db)
    listing = await service.transition(
        listing_id,
        to_status=payload.to_status,
        actor=admin,
        reason=payload.reason,
        as_moderator=True,
    )
    return _listing_out(service, listing)


@router.post("/admin/search/reindex")
async def reindex(admin: Moderator, db: DbSession) -> dict:
    _ = admin
    service = ListingService(db)
    count = await service.reindex_all()
    return {"indexed": count, "backend": get_search_port().backend_name}


@router.get("/listings/search", response_model=SearchResponse)
async def search_listings(
    db: DbSession,
    q: str | None = None,
    category_id: str | None = None,
    brand_id: str | None = None,
    condition_type: str | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    sort: str = Query(default="newest"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> SearchResponse:
    search = get_search_port()
    result = await search.search(
        SearchQuery(
            q=q,
            category_id=category_id,
            brand_id=brand_id,
            condition_type=condition_type,
            min_price=min_price,
            max_price=max_price,
            sort=sort,
            page=page,
            page_size=page_size,
        )
    )
    service = ListingService(db)
    listings = await service.get_by_ids(result.listing_ids)
    # Filter to published only (authoritative)
    listings = [l for l in listings if l.status == ListingStatus.PUBLISHED]
    return SearchResponse(
        items=[_listing_out(service, l) for l in listings],
        total=result.total,
        page=page,
        page_size=page_size,
        backend=result.backend,
    )


@router.get("/listings/{listing_id}", response_model=ListingOut)
async def get_listing(listing_id: str, db: DbSession) -> ListingOut:
    service = ListingService(db)
    listing = await service.get_public(listing_id)
    return _listing_out(service, listing)
