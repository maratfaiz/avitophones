from __future__ import annotations

import datetime as dt
from decimal import Decimal
from statistics import median

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Listing, ListingStatus

settings = get_settings()


def _query_prices(
    db: Session,
    listing: Listing,
    cutoff: dt.datetime,
    *,
    use_city: bool,
    use_storage: bool,
) -> list[Decimal]:
    stmt = select(Listing.price).where(
        Listing.id != listing.id,
        Listing.status == ListingStatus.active.value,
        Listing.scraped_at >= cutoff,
    )
    if listing.model:
        stmt = stmt.where(Listing.model == listing.model)
    if use_storage and listing.storage_gb:
        stmt = stmt.where(Listing.storage_gb == listing.storage_gb)
    if use_city and listing.city:
        stmt = stmt.where(Listing.city == listing.city)

    return [Decimal(str(p)) for p in db.execute(stmt).scalars().all()]


def estimate_market_price(
    db: Session,
    listing: Listing,
    lookback_days: int | None = None,
    min_samples: int = 3,
) -> Decimal | None:
    """Median price of comparable active listings (same model, ideally same
    storage/city) posted within the lookback window. Progressively widens
    the comparison group (city -> region-agnostic -> storage-agnostic) when
    there isn't enough data, and returns None if nothing comparable exists
    at all instead of guessing.
    """
    if not listing.model:
        return None

    lookback_days = lookback_days or settings.market_lookback_days
    cutoff = dt.datetime.now(dt.UTC) - dt.timedelta(days=lookback_days)

    for use_city, use_storage in ((True, True), (False, True), (False, False)):
        prices = _query_prices(db, listing, cutoff, use_city=use_city, use_storage=use_storage)
        if len(prices) >= min_samples:
            return median(prices)

    prices = _query_prices(db, listing, cutoff, use_city=False, use_storage=False)
    if prices:
        return median(prices)

    return None
