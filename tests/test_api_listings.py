import datetime as dt
from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import app
from app.models import Listing, ListingCheck, ListingStatus

client = TestClient(app)


def _seed_listing(db_session, avito_id, price, score=None, expected_profit=None, city="Москва", model="iPhone 13"):
    listing = Listing(
        avito_id=avito_id,
        url="https://example.com",
        title=f"{model} listing {avito_id}",
        price=price,
        model=model,
        storage_gb=128,
        city=city,
        status=ListingStatus.active.value,
        posted_at=dt.datetime.now(dt.UTC),
        scraped_at=dt.datetime.now(dt.UTC),
    )
    db_session.add(listing)
    db_session.flush()
    if score is not None:
        db_session.add(ListingCheck(listing_id=listing.id, score=score, expected_profit=expected_profit))
    db_session.commit()
    return listing


def test_list_listings_empty_returns_empty_page():
    response = client.get("/api/v1/listings")
    assert response.status_code == 200
    body = response.json()
    assert body["items"] == []
    assert body["total"] == 0


def test_list_listings_filters_by_price_range(db_session):
    _seed_listing(db_session, "a1", Decimal("20000"))
    _seed_listing(db_session, "a2", Decimal("40000"))

    response = client.get("/api/v1/listings", params={"price_min": 30000})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["avito_id"] == "a2"


def test_list_listings_pagination(db_session):
    for i in range(5):
        _seed_listing(db_session, f"p{i}", Decimal("10000") + i)

    response = client.get("/api/v1/listings", params={"page": 1, "page_size": 2})
    body = response.json()
    assert body["total"] == 5
    assert len(body["items"]) == 2


def test_get_listing_detail(db_session):
    listing = _seed_listing(db_session, "d1", Decimal("15000"), score=7, expected_profit=Decimal("3000"))

    response = client.get(f"/api/v1/listings/{listing.id}")
    assert response.status_code == 200
    body = response.json()
    assert body["avito_id"] == "d1"
    assert body["check"]["score"] == 7


def test_get_listing_detail_missing_returns_404():
    response = client.get("/api/v1/listings/999999")
    assert response.status_code == 404
