import datetime as dt
from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import app
from app.models import Listing, ListingCheck, ListingStatus

client = TestClient(app)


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


def test_deal_endpoint_returns_price_engine_and_checklist(db_session):
    for i, price in enumerate([Decimal("34000"), Decimal("35000"), Decimal("36000")]):
        _comparable(db_session, i, price)

    listing = Listing(
        avito_id="target",
        url="https://example.com",
        title="iPhone 13, как новый",
        description="Продаю срочно, экран меняли",
        price=Decimal("28000"),
        model="iPhone 13",
        storage_gb=128,
        city="Москва",
        status=ListingStatus.active.value,
        scraped_at=dt.datetime.now(dt.UTC),
    )
    db_session.add(listing)
    db_session.flush()
    db_session.add(ListingCheck(listing_id=listing.id, screen_original=False, imei_valid=True, score=3))
    db_session.commit()

    response = client.get(f"/api/v1/deal/{listing.id}")
    assert response.status_code == 200
    body = response.json()

    assert body["price_engine"]["market_price"] == "35000.00" or body["price_engine"]["market_price"] == 35000
    assert body["price_engine"]["deal_score"] is not None
    assert body["price_engine"]["liquidity_score"] is not None
    assert "risk:ScreenReplaced" in body["risks"]
    assert body["reason"] is not None

    checklist_by_key = {item["key"]: item for item in body["checklist"]}
    assert checklist_by_key["screen"]["ok"] is False
    assert checklist_by_key["imei"]["ok"] is True


def test_deal_endpoint_404_for_missing_listing():
    response = client.get("/api/v1/deal/999999")
    assert response.status_code == 404
