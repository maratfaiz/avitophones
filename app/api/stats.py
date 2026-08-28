from __future__ import annotations

from decimal import Decimal
from statistics import median

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Listing
from app.schemas import StatsItem, StatsResponse

router = APIRouter(prefix="/api/v1/stats", tags=["stats"])


@router.get("", response_model=StatsResponse)
def get_stats(
    db: Session = Depends(get_db),
    city: str | None = None,
    model: str | None = None,
) -> StatsResponse:
    stmt = select(Listing.model, Listing.city, Listing.price)
    if city:
        stmt = stmt.where(Listing.city == city)
    if model:
        stmt = stmt.where(Listing.model == model)

    groups: dict[tuple[str | None, str | None], list[Decimal]] = {}
    for row_model, row_city, price in db.execute(stmt).all():
        groups.setdefault((row_model, row_city), []).append(Decimal(str(price)))

    items = [
        StatsItem(
            model=key[0],
            city=key[1],
            count=len(prices),
            avg_price=(sum(prices) / len(prices)).quantize(Decimal("0.01")),
            median_price=median(prices),
            min_price=min(prices),
            max_price=max(prices),
        )
        for key, prices in groups.items()
    ]

    return StatsResponse(items=items)
