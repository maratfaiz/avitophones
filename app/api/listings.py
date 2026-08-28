from __future__ import annotations

from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.db import get_db
from app.models import Listing, ListingCheck
from app.schemas import ListingDetailOut, ListingListResponse, ListingOut

router = APIRouter(prefix="/api/v1/listings", tags=["listings"])

SORT_FIELDS = {
    "price": Listing.price,
    "-price": Listing.price,
    "date": Listing.posted_at,
    "-date": Listing.posted_at,
    "score": ListingCheck.score,
    "-score": ListingCheck.score,
    "profit": ListingCheck.expected_profit,
    "-profit": ListingCheck.expected_profit,
}


@router.get("", response_model=ListingListResponse)
def list_listings(
    db: Session = Depends(get_db),
    city: str | None = None,
    brand: str | None = None,
    model: str | None = None,
    condition_key: str | None = None,
    storage_gb: int | None = None,
    price_min: Decimal | None = None,
    price_max: Decimal | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    min_score: int | None = None,
    min_profit: Decimal | None = None,
    sort: str = Query(default="-date"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> ListingListResponse:
    stmt = select(Listing).outerjoin(ListingCheck, ListingCheck.listing_id == Listing.id)

    if city:
        stmt = stmt.where(Listing.city == city)
    if brand:
        stmt = stmt.where(Listing.brand == brand)
    if model:
        stmt = stmt.where(Listing.model == model)
    if condition_key:
        stmt = stmt.where(Listing.condition_key == condition_key)
    if storage_gb:
        stmt = stmt.where(Listing.storage_gb == storage_gb)
    if price_min is not None:
        stmt = stmt.where(Listing.price >= price_min)
    if price_max is not None:
        stmt = stmt.where(Listing.price <= price_max)
    if date_from is not None:
        stmt = stmt.where(Listing.posted_at >= date_from)
    if date_to is not None:
        stmt = stmt.where(Listing.posted_at <= date_to)
    if min_score is not None:
        stmt = stmt.where(ListingCheck.score >= min_score)
    if min_profit is not None:
        stmt = stmt.where(ListingCheck.expected_profit >= min_profit)

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()

    sort_col = SORT_FIELDS.get(sort, Listing.posted_at)
    stmt = stmt.order_by(sort_col.desc().nulls_last() if sort.startswith("-") else sort_col.asc().nulls_last())

    stmt = stmt.options(joinedload(Listing.check)).offset((page - 1) * page_size).limit(page_size)
    listings = db.execute(stmt).unique().scalars().all()

    return ListingListResponse(
        items=[ListingOut.model_validate(item) for item in listings],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{listing_id}", response_model=ListingDetailOut)
def get_listing(listing_id: int, db: Session = Depends(get_db)) -> ListingDetailOut:
    listing = db.get(Listing, listing_id)
    if listing is None:
        raise HTTPException(status_code=404, detail="Listing not found")
    return ListingDetailOut.model_validate(listing)
