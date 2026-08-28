from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models import SellerType

# ---------------------------------------------------------------------------
# Raw provider payloads (collector -> dedup service)
# ---------------------------------------------------------------------------


class RawSeller(BaseModel):
    avito_seller_id: str
    seller_type: SellerType = SellerType.individual
    name: str | None = None
    registration_date: date | None = None
    rating: Decimal | None = None
    reviews_count: int | None = None


class RawListing(BaseModel):
    avito_id: str
    url: str
    title: str
    description: str | None = None
    category: str | None = None
    price: Decimal
    currency: str = "RUB"
    city: str | None = None
    region: str | None = None
    seller: RawSeller | None = None
    model: str | None = None
    storage_gb: int | None = None
    color: str | None = None
    condition: str | None = None
    images: list[str] = Field(default_factory=list)
    delivery_available: bool = False
    posted_at: datetime | None = None
    raw_data: dict = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Search / collection jobs
# ---------------------------------------------------------------------------


class SearchRequest(BaseModel):
    city: str | None = None
    model: str | None = None
    storage_gb: int | None = None
    price_min: Decimal | None = None
    price_max: Decimal | None = None
    condition: str | None = None
    keywords: str | None = None
    date_from: date | None = None
    date_to: date | None = None
    limit: int = Field(default=50, ge=1, le=500)

    @model_validator(mode="after")
    def _check_price_range(self) -> SearchRequest:
        if self.price_min is not None and self.price_max is not None and self.price_min > self.price_max:
            raise ValueError("price_min must be <= price_max")
        return self


class SearchJobResponse(BaseModel):
    job_id: str
    status: str


class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    result_count: int
    error: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None


# ---------------------------------------------------------------------------
# Listings
# ---------------------------------------------------------------------------


class SellerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    avito_seller_id: str
    seller_type: str
    name: str | None = None
    rating: Decimal | None = None
    reviews_count: int
    registration_date: date | None = None


class ListingCheckOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    score: int
    critical_fail: bool
    issues: list[str]
    has_photos: bool
    imei_valid: bool | None = None
    icloud_locked: bool | None = None
    screen_original: bool | None = None
    battery_health: int | None = None
    face_id_ok: bool | None = None
    camera_ok: bool | None = None
    network_ok: bool | None = None
    seller_ok: bool | None = None
    market_price_estimate: Decimal | None = None
    max_buy_price: Decimal | None = None
    expected_profit: Decimal | None = None
    computed_at: datetime


class ListingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    avito_id: str
    title: str
    price: Decimal
    currency: str
    city: str | None = None
    model: str | None = None
    storage_gb: int | None = None
    condition: str | None = None
    posted_at: datetime | None = None
    has_photos: bool
    images: list[str] = Field(default_factory=list)
    check: ListingCheckOut | None = None


class ListingDetailOut(ListingOut):
    url: str
    description: str | None = None
    category: str | None = None
    region: str | None = None
    color: str | None = None
    delivery_available: bool
    seller: SellerOut | None = None


class ListingListResponse(BaseModel):
    items: list[ListingOut]
    total: int
    page: int
    page_size: int


# ---------------------------------------------------------------------------
# Saved filters / alerts
# ---------------------------------------------------------------------------


class SavedFilterCreate(BaseModel):
    name: str
    params: SearchRequest


class SavedFilterUpdate(BaseModel):
    name: str | None = None
    params: SearchRequest | None = None
    is_active: bool | None = None


class SavedFilterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    params: dict
    is_active: bool
    created_at: datetime
    updated_at: datetime


class AlertCreate(BaseModel):
    filter_id: int
    channel: str
    destination: str


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filter_id: int
    channel: str
    destination: str
    is_active: bool
    created_at: datetime


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------


class StatsItem(BaseModel):
    model: str | None
    city: str | None
    count: int
    avg_price: Decimal
    median_price: Decimal
    min_price: Decimal
    max_price: Decimal


class StatsResponse(BaseModel):
    items: list[StatsItem]
