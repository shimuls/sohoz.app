from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.auth import UserOut
from app.schemas.users import AddressCreateRequest, AddressOut, ProfileUpdateRequest
from app.user.service import UserService

router = APIRouter(prefix="/me", tags=["me"])


@router.get("", response_model=UserOut)
async def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)


@router.patch("", response_model=UserOut)
async def update_me(
    payload: ProfileUpdateRequest, user: CurrentUser, db: DbSession
) -> UserOut:
    service = UserService(db)
    updated = await service.update_profile(user, full_name=payload.full_name)
    return UserOut.model_validate(updated)


@router.get("/addresses", response_model=list[AddressOut])
async def list_addresses(user: CurrentUser, db: DbSession) -> list[AddressOut]:
    service = UserService(db)
    fresh = await service.get_user(user.id)
    return [AddressOut.model_validate(a) for a in fresh.addresses]


@router.post("/addresses", response_model=AddressOut)
async def create_address(
    payload: AddressCreateRequest, user: CurrentUser, db: DbSession
) -> AddressOut:
    service = UserService(db)
    fresh = await service.get_user(user.id)
    address = await service.add_address(
        fresh,
        label=payload.label,
        division=payload.division,
        district=payload.district,
        upazila=payload.upazila,
        area=payload.area,
        line=payload.line,
        is_default=payload.is_default,
    )
    return AddressOut.model_validate(address)


@router.delete("/addresses/{address_id}")
async def delete_address(address_id: str, user: CurrentUser, db: DbSession) -> dict[str, str]:
    service = UserService(db)
    await service.delete_address(user, address_id)
    return {"status": "ok"}
