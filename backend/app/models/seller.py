from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base

if TYPE_CHECKING:
    from app.models.user import User


def _uuid() -> str:
    return str(uuid.uuid4())


class SellerProfile(Base):
    __tablename__ = "seller_profiles"
    __table_args__ = (UniqueConstraint("user_id", name="uq_seller_profile_user"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    seller_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="DRAFT")
    legal_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    business_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    trade_licence: Mapped[str | None] = mapped_column(String(128), nullable=True)
    tax_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    cod_only_enabled: Mapped[bool] = mapped_column(default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.utc_timestamp(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.utc_timestamp(),
        onupdate=func.utc_timestamp(),
        nullable=False,
    )

    user: Mapped[User] = relationship("User", back_populates="seller_profile")
    applications: Mapped[list[SellerApplication]] = relationship(
        back_populates="seller_profile", lazy="selectin"
    )
    store: Mapped[Store | None] = relationship(
        back_populates="seller_profile", uselist=False, lazy="selectin"
    )
    payment_accounts: Mapped[list[SellerPaymentAccount]] = relationship(
        back_populates="seller_profile", lazy="selectin"
    )


class SellerApplication(Base):
    __tablename__ = "seller_applications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    seller_profile_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("seller_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.utc_timestamp(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.utc_timestamp(),
        onupdate=func.utc_timestamp(),
        nullable=False,
    )

    seller_profile: Mapped[SellerProfile] = relationship(back_populates="applications")
    documents: Mapped[list[SellerDocument]] = relationship(
        back_populates="application", lazy="selectin"
    )


class SellerDocument(Base):
    __tablename__ = "seller_documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    application_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("seller_applications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    doc_type: Mapped[str] = mapped_column(String(64), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    content_type: Mapped[str] = mapped_column(String(128), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.utc_timestamp(), nullable=False
    )

    application: Mapped[SellerApplication] = relationship(back_populates="documents")


class Store(Base):
    __tablename__ = "stores"
    __table_args__ = (UniqueConstraint("seller_profile_id", name="uq_store_seller"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    seller_profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("seller_profiles.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="DRAFT")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.utc_timestamp(), nullable=False
    )

    seller_profile: Mapped[SellerProfile] = relationship(back_populates="store")


class SellerPaymentAccount(Base):
    __tablename__ = "seller_payment_accounts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    seller_profile_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("seller_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="SANDBOX")
    credentials_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_sandbox: Mapped[bool] = mapped_column(default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.utc_timestamp(), nullable=False
    )

    seller_profile: Mapped[SellerProfile] = relationship(back_populates="payment_accounts")
