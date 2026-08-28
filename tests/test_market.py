import datetime as dt
from decimal import Decimal

from app.models import Listing, ListingStatus
from app.services.market import estimate_market_price


def _make_listing(db_session, **kwargs):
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


def test_market_price_uses_median_of_comparable_listings(db_session):
    for i, price in enumerate([Decimal("30000"), Decimal("35000"), Decimal("40000")]):
        _make_listing(
            db_session, avito_id=f"c{i}", price=price, model="iPhone 13", storage_gb=128, city="Москва"
        )

    target = _make_listing(
        db_session, avito_id="target", price=Decimal("28000"), model="iPhone 13", storage_gb=128, city="Москва"
    )
    db_session.commit()

    assert estimate_market_price(db_session, target) == Decimal("35000")


def test_market_price_falls_back_when_no_city_match(db_session):
    for i, price in enumerate([Decimal("30000"), Decimal("32000"), Decimal("34000")]):
        _make_listing(
            db_session, avito_id=f"c{i}", price=price, model="iPhone 13", storage_gb=128, city="Казань"
        )

    target = _make_listing(
        db_session, avito_id="target", price=Decimal("28000"), model="iPhone 13", storage_gb=128, city="Москва"
    )
    db_session.commit()

    assert estimate_market_price(db_session, target) == Decimal("32000")


def test_market_price_is_none_without_comparables(db_session):
    target = _make_listing(db_session, avito_id="lonely", price=Decimal("28000"), model="Unknown Model X")
    db_session.commit()

    assert estimate_market_price(db_session, target) is None
