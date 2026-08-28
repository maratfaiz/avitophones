import datetime as dt
from decimal import Decimal

from app.models import Listing, ListingStatus
from app.services.evaluation import evaluate_listing


def _comparable(db_session, i, price):
    listing = Listing(
        avito_id=f"comp-{i}",
        url="https://example.com",
        title="iPhone 13",
        price=price,
        model="iPhone 13",
        storage_gb=128,
        city="Москва",
        status=ListingStatus.active.value,
        scraped_at=dt.datetime.now(dt.UTC),
    )
    db_session.add(listing)
    return listing


def test_evaluate_listing_computes_score_and_profit(db_session):
    for i, price in enumerate([Decimal("34000"), Decimal("35000"), Decimal("36000")]):
        _comparable(db_session, i, price)

    listing = Listing(
        avito_id="target",
        url="https://example.com",
        title="iPhone 13, как новый",
        description="iCloud чист, не в блоке. IMEI: 356789102345678",
        price=Decimal("28000"),
        model="iPhone 13",
        storage_gb=128,
        city="Москва",
        condition="как новый",
        has_photos=True,
        status=ListingStatus.active.value,
        scraped_at=dt.datetime.now(dt.UTC),
    )
    db_session.add(listing)
    db_session.flush()

    check = evaluate_listing(db_session, listing)
    db_session.commit()

    assert check.market_price_estimate == Decimal("35000")
    assert check.expected_profit == Decimal("6000")
    assert check.icloud_locked is False
    assert check.imei_valid is True
    assert check.score > 0
    assert not check.critical_fail


def test_evaluate_listing_handles_missing_market_data(db_session):
    listing = Listing(
        avito_id="lonely",
        url="https://example.com",
        title="Nokia 3310",
        price=Decimal("2000"),
        model="Nokia 3310",
        status=ListingStatus.active.value,
        scraped_at=dt.datetime.now(dt.UTC),
    )
    db_session.add(listing)
    db_session.flush()

    check = evaluate_listing(db_session, listing)
    db_session.commit()

    assert check.market_price_estimate is None
    assert check.expected_profit is None
    assert check.max_buy_price is None
