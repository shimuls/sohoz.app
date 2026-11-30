"""Seed roles and bootstrap admin on API startup."""

from __future__ import annotations

import logging

from sqlalchemy import select

from app.core.config import settings
from app.core.db import SessionLocal
from app.core.security import hash_password
from app.models.enums import AccountStatus, RoleCode
from app.models.user import Role, User, UserRole

logger = logging.getLogger(__name__)

ROLE_DEFS = [
    (RoleCode.BUYER, "Marketplace buyer"),
    (RoleCode.INDIVIDUAL_SELLER, "Individual seller"),
    (RoleCode.BUSINESS_SELLER, "Business seller"),
    (RoleCode.CUSTOMER_SUPPORT, "Customer support"),
    (RoleCode.CATALOGUE_MANAGER, "Catalogue manager"),
    (RoleCode.COMPLIANCE_OPERATOR, "Compliance operator"),
    (RoleCode.FINANCE_OPERATOR, "Finance operator"),
    (RoleCode.ADMIN, "Administrator"),
    (RoleCode.SUPER_ADMIN, "Super administrator"),
]


async def bootstrap() -> None:
    async with SessionLocal() as db:
        for code, description in ROLE_DEFS:
            existing = await db.scalar(select(Role).where(Role.code == code))
            if existing is None:
                db.add(Role(code=code, description=description))
        await db.flush()

        admin_email = settings.bootstrap_admin_email
        admin = await db.scalar(select(User).where(User.email == admin_email))
        if admin is None:
            admin = User(
                email=admin_email,
                mobile=None,
                full_name="SOHOZ Admin",
                password_hash=hash_password(settings.bootstrap_admin_password),
                status=AccountStatus.ACTIVE,
            )
            db.add(admin)
            await db.flush()
            for code in (RoleCode.SUPER_ADMIN, RoleCode.ADMIN, RoleCode.BUYER):
                role = await db.scalar(select(Role).where(Role.code == code))
                if role:
                    db.add(UserRole(user_id=admin.id, role_id=role.id))
            logger.warning(
                "Bootstrapped SUPER_ADMIN %s (change BOOTSTRAP_ADMIN_PASSWORD)",
                admin_email,
            )
        await db.commit()
