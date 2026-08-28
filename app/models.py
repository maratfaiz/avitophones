from __future__ import annotations

import datetime as dt
import enum
import uuid
from decimal import Decimal

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class SellerType(str, enum.Enum):
    individual = "individual"
    business = "business"


class ListingStatus(str, enum.Enum):
    active = "active"
    reserved = "reserved"
    removed = "removed"


class ConditionKey(str, enum.Enum):
    excellent = "excellent"
    good = "good"
    fair = "fair"
    parts = "parts"


class UserRole(str, enum.Enum):
    user = "user"
    admin = "admin"


class NotifyFrequency(str, enum.Enum):
    instant = "instant"
    daily = "daily"
    weekly = "weekly"


class ImeiCheckTier(str, enum.Enum):
    free = "free"
    paid = "paid"


class ImeiCheckStatus(str, enum.Enum):
    pending = "pending"
    completed = "completed"
    failed = "failed"


class SubscriptionPlan(str, enum.Enum):
    free = "free"
    pro = "pro"


class SubscriptionStatus(str, enum.Enum):
    active = "active"
    canceled = "canceled"
    past_due = "past_due"


class JobStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class AlertChannel(str, enum.Enum):
    email = "email"
    telegram = "telegram"


def _uuid() -> str:
    return uuid.uuid4().hex


class Seller(Base):
    __tablename__ = "sellers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    avito_seller_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    seller_type: Mapped[str] = mapped_column(String(16), default=SellerType.individual.value)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    registration_date: Mapped[dt.date | None] = mapped_column(nullable=True)
    rating: Mapped[Decimal | None] = mapped_column(Numeric(3, 2), nullable=True)
    reviews_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    listings: Mapped[list[Listing]] = relationship(back_populates="seller")


class Listing(Base):
    __tablename__ = "listings"
    __table_args__ = (UniqueConstraint("avito_id", name="uq_listings_avito_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    avito_id: Mapped[str] = mapped_column(String(64), index=True)
    url: Mapped[str] = mapped_column(String(1024))
    title: Mapped[str] = mapped_column(String(512))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str | None] = mapped_column(String(255), nullable=True)

    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    currency: Mapped[str] = mapped_column(String(8), default="RUB")

    city: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    region: Mapped[str | None] = mapped_column(String(128), nullable=True)

    seller_id: Mapped[int | None] = mapped_column(ForeignKey("sellers.id"), nullable=True)

    brand: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    model: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    storage_gb: Mapped[int | None] = mapped_column(Integer, nullable=True)
    color: Mapped[str | None] = mapped_column(String(64), nullable=True)
    condition: Mapped[str | None] = mapped_column(String(64), nullable=True)
    condition_key: Mapped[str | None] = mapped_column(String(16), nullable=True)

    has_photos: Mapped[bool] = mapped_column(Boolean, default=False)
    delivery_available: Mapped[bool] = mapped_column(Boolean, default=False)
    images: Mapped[list] = mapped_column(JSON, default=list)
    raw_data: Mapped[dict] = mapped_column(JSON, default=dict)

    status: Mapped[str] = mapped_column(String(16), default=ListingStatus.active.value)

    posted_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    scraped_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    seller: Mapped[Seller | None] = relationship(back_populates="listings")
    price_history: Mapped[list[PriceHistory]] = relationship(
        back_populates="listing", cascade="all, delete-orphan"
    )
    check: Mapped[ListingCheck | None] = relationship(
        back_populates="listing", uselist=False, cascade="all, delete-orphan"
    )


class PriceHistory(Base):
    __tablename__ = "price_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id"), index=True)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    recorded_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    listing: Mapped[Listing] = relationship(back_populates="price_history")


class ListingCheck(Base):
    __tablename__ = "listing_checks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id"), unique=True, index=True)

    has_photos: Mapped[bool] = mapped_column(Boolean, default=False)
    imei_valid: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    icloud_locked: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    screen_original: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    battery_health: Mapped[int | None] = mapped_column(Integer, nullable=True)
    face_id_ok: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    camera_ok: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    network_ok: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    seller_ok: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    score: Mapped[int] = mapped_column(Integer, default=0)
    critical_fail: Mapped[bool] = mapped_column(Boolean, default=False)
    issues: Mapped[list] = mapped_column(JSON, default=list)

    market_price_estimate: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    max_buy_price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    expected_profit: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)

    computed_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    listing: Mapped[Listing] = relationship(back_populates="check")


class SavedFilter(Base):
    __tablename__ = "saved_filters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(255))
    params: Mapped[dict] = mapped_column(JSON, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    alerts: Mapped[list[Alert]] = relationship(
        back_populates="saved_filter", cascade="all, delete-orphan"
    )


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    filter_id: Mapped[int] = mapped_column(ForeignKey("saved_filters.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    channel: Mapped[str] = mapped_column(String(16))
    destination: Mapped[str] = mapped_column(String(255))
    consent: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_notified_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    saved_filter: Mapped[SavedFilter] = relationship(back_populates="alerts")


class CollectionJob(Base):
    __tablename__ = "collection_jobs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True, nullable=True)
    params: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(16), default=JobStatus.pending.value)
    result_count: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    started_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    default_city: Mapped[str | None] = mapped_column(String(128), nullable=True)
    role: Mapped[str] = mapped_column(String(16), default=UserRole.user.value)

    telegram_chat_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    notify_email_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_telegram_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    notify_frequency: Mapped[str] = mapped_column(String(16), default=NotifyFrequency.instant.value)
    notifications_consent: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Subscription(Base):
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, index=True)
    plan: Mapped[str] = mapped_column(String(16), default=SubscriptionPlan.free.value)
    status: Mapped[str] = mapped_column(String(16), default=SubscriptionStatus.active.value)
    current_period_end: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class ImeiCheck(Base):
    __tablename__ = "imei_checks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    listing_id: Mapped[int | None] = mapped_column(ForeignKey("listings.id"), nullable=True)
    imei: Mapped[str] = mapped_column(String(32))
    tier: Mapped[str] = mapped_column(String(16), default=ImeiCheckTier.free.value)
    status: Mapped[str] = mapped_column(String(16), default=ImeiCheckStatus.pending.value)
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
