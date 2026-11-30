from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.user import Address, User


class UserService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_user(self, user_id: str) -> User:
        user = await self.db.scalar(
            select(User)
            .options(selectinload(User.roles), selectinload(User.addresses))
            .where(User.id == user_id)
        )
        if user is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
        return user

    async def update_profile(self, user: User, *, full_name: str | None) -> User:
        if full_name is not None:
            user.full_name = full_name
        await self.db.commit()
        return await self.get_user(user.id)

    async def add_address(
        self,
        user: User,
        *,
        label: str | None,
        division: str,
        district: str,
        upazila: str,
        area: str,
        line: str,
        is_default: bool,
    ) -> Address:
        if is_default:
            for existing in user.addresses:
                existing.is_default = False
        address = Address(
            user_id=user.id,
            label=label,
            division=division,
            district=district,
            upazila=upazila,
            area=area,
            line=line,
            is_default=is_default or not user.addresses,
        )
        self.db.add(address)
        await self.db.commit()
        await self.db.refresh(address)
        return address

    async def delete_address(self, user: User, address_id: str) -> None:
        address = await self.db.get(Address, address_id)
        if address is None or address.user_id != user.id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Address not found")
        await self.db.delete(address)
        await self.db.commit()
