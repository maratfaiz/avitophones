import datetime as dt
from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import app
from app.models import Listing, ListingStatus

client = TestClient(app)


def test_stats_empty_returns_empty_items():
    response = client.get("/api/v1/stats")
    assert response.status_code == 200
    assert response.json()["items"] == []


def test_stats_groups_by_model_and_city(db_session):
    for price in [Decimal("30000"), Decimal("34000")]:
        db_session.add(
            Listing(
                avito_id=f"s-{price}",
                url="https://example.com",
                title="iPhone 13",
                price=price,
                model="iPhone 13",
                city="Москва",
                status=ListingStatus.active.value,
                scraped_at=dt.datetime.now(dt.UTC),
            )
        )
    db_session.commit()

    response = client.get("/api/v1/stats", params={"model": "iPhone 13", "city": "Москва"})
    body = response.json()
    assert body["items"][0]["count"] == 2
    assert Decimal(str(body["items"][0]["avg_price"])) == Decimal("32000.00")
