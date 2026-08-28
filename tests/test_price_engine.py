import datetime as dt
from decimal import Decimal

from app.models import Listing, ListingStatus
from app.services.price_engine import (
    compute_deal_score,
    compute_liquidity_score,
    compute_market_price,
    compute_price_engine,
)


def _listing(db_session, **kwargs):
    defaults = dict(
        url="https://example.com",
        title="test",
        status=ListingStatus.active.value,
        scraped_at=dt.datetime.now(dt.UTC),
    )
    defaults.update(kwargs)
    listing = Listing(**defaults)
    db_session.add(listing)
    db_session.flush()
    return listing


def test_market_price_is_weighted_median_of_comparables(db_session):
    for i, price in enumerate([Decimal("30000"), Decimal("35000"), Decimal("40000")]):
        _listing(
            db_session,
            avito_id=f"c{i}",
            price=price,
            model="iPhone 13",
            storage_gb=128,
            city="Москва",
            condition_key="excellent",
        )

    target = _listing(
        db_session,
        avito_id="target",
        price=Decimal("28000"),
        model="iPhone 13",
        storage_gb=128,
        city="Москва",
        condition_key="excellent",
    )
    db_session.commit()

    market_price = compute_market_price(db_session, target)
    assert market_price == Decimal("35000")


def test_market_price_none_without_comparables(db_session):
    target = _listing(db_session, avito_id="lonely", price=Decimal("2000"), model="Nokia 3310")
    db_session.commit()
    assert compute_market_price(db_session, target) is None


def test_expected_sale_and_max_buy_price_formulas(db_session):
    for i, price in enumerate([Decimal("35000"), Decimal("35000"), Decimal("35000")]):
        _listing(db_session, avito_id=f"c{i}", price=price, model="iPhone 13", storage_gb=128, city="Москва")

    target = _listing(
        db_session, avito_id="target", price=Decimal("28000"), model="iPhone 13", storage_gb=128, city="Москва"
    )
    db_session.commit()

    result = compute_price_engine(
        db_session, target, repair_cost=Decimal("1000"), desired_profit=Decimal("5000")
    )
    assert result.market_price == Decimal("35000")
    assert result.expected_sale_price == Decimal("33950.00")  # 35000 * 0.97
    assert result.maximum_buy_price == Decimal("27950.00")  # 33950 - 1000 - 5000


def test_deal_score_capped_when_critical_risk():
    high_liquidity = Decimal("90")
    score_without_risk = compute_deal_score(Decimal("0.5"), high_liquidity, critical_risk=False)
    score_with_risk = compute_deal_score(Decimal("0.5"), high_liquidity, critical_risk=True)
    assert score_without_risk > score_with_risk
    assert score_with_risk <= Decimal("20")


def test_deal_score_is_bounded_0_100():
    score = compute_deal_score(Decimal("5"), Decimal("100"), critical_risk=False)
    assert Decimal("0") <= score <= Decimal("100")
    score_low = compute_deal_score(Decimal("-5"), Decimal("0"), critical_risk=False)
    assert Decimal("0") <= score_low <= Decimal("100")


def test_liquidity_score_prefers_popular_model_and_below_market_price():
    listing_popular = Listing(avito_id="p1", url="u", title="t", price=Decimal("30000"), model="iPhone 13")
    listing_unpopular = Listing(avito_id="p2", url="u", title="t", price=Decimal("30000"), model="Nokia 3310")

    popular_score = compute_liquidity_score(listing_popular, market_price=Decimal("35000"))
    unpopular_score = compute_liquidity_score(listing_unpopular, market_price=Decimal("35000"))
    assert popular_score > unpopular_score

    at_market_score = compute_liquidity_score(listing_popular, market_price=Decimal("30000"))
    assert popular_score > at_market_score
