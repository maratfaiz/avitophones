from __future__ import annotations

import csv
import datetime as dt
import io
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Listing, ListingStatus

settings = get_settings()

POPULAR_MODELS = {
    "iPhone 12",
    "iPhone 13",
    "iPhone 13 Pro",
    "iPhone 14",
    "Samsung Galaxy S22",
    "Samsung Galaxy S23 Ultra",
}


@dataclass
class PriceEngineResult:
    market_price: Decimal | None
    expected_sale_price: Decimal | None
    maximum_buy_price: Decimal | None
    deal_score: Decimal
    liquidity_score: Decimal
    roi: Decimal | None


def _comparable_weight(candidate: Listing, target: Listing, now: dt.datetime) -> Decimal:
    """Weight a comparable listing by recency, region, memory and condition
    match - all coefficients below are the config knobs the spec asks for
    ("вес может зависеть от давности объявления, близости региона, объёма
    памяти и состояния")."""
    scraped_at = candidate.scraped_at or now
    if scraped_at.tzinfo is None:
        scraped_at = scraped_at.replace(tzinfo=dt.UTC)
    age_days = max((now - scraped_at).days, 0)
    lookback = Decimal(str(settings.market_lookback_days)) or Decimal("30")
    recency_weight = Decimal("1") / (Decimal("1") + Decimal(age_days) / lookback)
    region_weight = Decimal("1") if candidate.city == target.city else Decimal("0.5")
    memory_weight = Decimal("1") if candidate.storage_gb == target.storage_gb else Decimal("0.6")
    condition_weight = Decimal("1") if candidate.condition_key == target.condition_key else Decimal("0.7")
    return recency_weight * region_weight * memory_weight * condition_weight


def _weighted_median(pairs: list[tuple[Decimal, Decimal]]) -> Decimal | None:
    if not pairs:
        return None
    ordered = sorted(pairs, key=lambda p: p[0])
    total_weight = sum((w for _, w in ordered), Decimal("0"))
    if total_weight <= 0:
        return ordered[len(ordered) // 2][0]

    half = total_weight / 2
    cumulative = Decimal("0")
    for price, weight in ordered:
        cumulative += weight
        if cumulative >= half:
            return price
    return ordered[-1][0]


def compute_market_price(db: Session, listing: Listing, lookback_days: int | None = None) -> Decimal | None:
    """Weighted median of comparable listings - the Market Price."""
    if not listing.model:
        return None

    lookback_days = lookback_days or settings.market_lookback_days
    cutoff = dt.datetime.now(dt.UTC) - dt.timedelta(days=lookback_days)

    stmt = select(Listing).where(
        Listing.id != listing.id,
        Listing.model == listing.model,
        Listing.status == ListingStatus.active.value,
        Listing.scraped_at >= cutoff,
    )
    comparables = db.execute(stmt).scalars().all()
    if not comparables:
        return None

    now = dt.datetime.now(dt.UTC)
    pairs = [(Decimal(str(c.price)), _comparable_weight(c, listing, now)) for c in comparables]
    return _weighted_median(pairs)


def compute_liquidity_score(listing: Listing, market_price: Decimal | None) -> Decimal:
    """0-100: popular models sell faster (higher base); priced at/below
    market adds a bonus, up to +30, since a cheaper-than-market phone
    typically moves quicker."""
    base = (
        settings.popular_model_liquidity_base
        if listing.model in POPULAR_MODELS
        else settings.unpopular_model_liquidity_base
    )
    bonus = Decimal("0")
    if market_price and market_price > 0:
        discount = (market_price - listing.price) / market_price
        bonus = max(Decimal("0"), min(discount, Decimal("0.3"))) * Decimal("100")
    return min(Decimal("100"), base + bonus).quantize(Decimal("0.1"))


def compute_deal_score(roi: Decimal | None, liquidity_score: Decimal, critical_risk: bool) -> Decimal:
    """0-100 combination of ROI and liquidity, weights configurable via
    settings.deal_score_weight_roi/liquidity. A critical risk (iCloud lock,
    water damage, ...) caps the score low regardless of the math."""
    roi_component = Decimal("0") if roi is None else max(Decimal("-1"), min(roi, Decimal("1"))) * Decimal("100")
    score = settings.deal_score_weight_roi * roi_component + settings.deal_score_weight_liquidity * liquidity_score
    score = max(Decimal("0"), min(score, Decimal("100")))
    if critical_risk:
        score = min(score, Decimal("20"))
    return score.quantize(Decimal("0.1"))


def compute_price_engine(
    db: Session,
    listing: Listing,
    *,
    repair_cost: Decimal | None = None,
    desired_profit: Decimal | None = None,
    critical_risk: bool = False,
) -> PriceEngineResult:
    """Market Price -> Expected Sale Price -> Maximum Buy Price -> Deal
    Score / Liquidity Score, per spec formulas:

    expected_sale_price = expected_sale_factor * market_price   (default 0.97)
    maximum_buy_price   = expected_sale_price - repair_cost - desired_profit
    """
    repair_cost = repair_cost if repair_cost is not None else settings.repair_cost_default
    desired_profit = desired_profit if desired_profit is not None else settings.desired_profit_default

    market_price = compute_market_price(db, listing)
    liquidity_score = compute_liquidity_score(listing, market_price)

    if market_price is None:
        return PriceEngineResult(
            market_price=None,
            expected_sale_price=None,
            maximum_buy_price=None,
            deal_score=compute_deal_score(None, liquidity_score, critical_risk),
            liquidity_score=liquidity_score,
            roi=None,
        )

    expected_sale_price = (market_price * settings.expected_sale_factor).quantize(Decimal("0.01"))
    maximum_buy_price = (expected_sale_price - repair_cost - desired_profit).quantize(Decimal("0.01"))

    roi = None
    if listing.price:
        profit = expected_sale_price - listing.price - repair_cost
        roi = (profit / listing.price).quantize(Decimal("0.0001"))

    deal_score = compute_deal_score(roi, liquidity_score, critical_risk)

    return PriceEngineResult(
        market_price=market_price,
        expected_sale_price=expected_sale_price,
        maximum_buy_price=maximum_buy_price,
        deal_score=deal_score,
        liquidity_score=liquidity_score,
        roi=roi,
    )


def export_csv(rows: list[tuple[Listing, PriceEngineResult]]) -> str:
    """Batch export for the admin panel: listing, price, and every Price
    Engine metric, one row per listing."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "listing_id",
            "avito_id",
            "price",
            "market_price",
            "expected_sale_price",
            "maximum_buy_price",
            "deal_score",
            "liquidity_score",
            "roi",
        ]
    )
    for listing, result in rows:
        writer.writerow(
            [
                listing.id,
                listing.avito_id,
                listing.price,
                result.market_price,
                result.expected_sale_price,
                result.maximum_buy_price,
                result.deal_score,
                result.liquidity_score,
                result.roi,
            ]
        )
    return buffer.getvalue()
