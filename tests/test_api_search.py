from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.models import JobStatus, Listing

client = TestClient(app)


def test_search_job_collects_and_persists_at_least_100_listings(db_session):
    response = client.post("/api/v1/search", json={"city": "Москва", "model": "iPhone 13", "limit": 120})
    assert response.status_code == 202
    job_id = response.json()["job_id"]

    status_response = client.get(f"/api/v1/search/{job_id}")
    assert status_response.status_code == 200
    body = status_response.json()
    assert body["status"] == JobStatus.completed.value
    assert body["result_count"] == 120

    listings = db_session.execute(select(Listing)).scalars().all()
    assert len(listings) == 120

    listings_response = client.get("/api/v1/listings", params={"page_size": 100})
    assert listings_response.json()["total"] == 120


def test_rerunning_same_search_deduplicates_listings(db_session):
    payload = {"city": "Москва", "model": "iPhone 13", "limit": 50}
    client.post("/api/v1/search", json=payload)
    client.post("/api/v1/search", json=payload)

    listings = db_session.execute(select(Listing)).scalars().all()
    assert len(listings) == 50


def test_search_status_for_unknown_job_returns_404():
    response = client.get("/api/v1/search/does-not-exist")
    assert response.status_code == 404


def test_search_rejects_invalid_price_range():
    response = client.post("/api/v1/search", json={"price_min": 5000, "price_max": 1000})
    assert response.status_code == 422
