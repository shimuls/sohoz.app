from collections.abc import Callable
from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_db
from app.identity.service import IdentityService
from app.models.enums import RoleCode
from app.models.user import User

DbSession = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(
    db: DbSession,
    sohoz_session: Annotated[str | None, Cookie(alias=settings.session_cookie_name)] = None,
) -> User:
    identity = IdentityService(db)
    user = await identity.resolve_session(sohoz_session)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_roles(*codes: RoleCode) -> Callable:
    allowed = {c.value for c in codes}

    async def _checker(user: CurrentUser) -> User:
        user_roles = {role.code for role in user.roles}
        if not user_roles.intersection(allowed):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient permissions")
        return user

    return _checker
