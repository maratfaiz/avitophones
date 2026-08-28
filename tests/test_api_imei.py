from fastapi.testclient import TestClient

from app.main import app
from tests.helpers import register_user

client = TestClient(app)


def test_imei_check_requires_auth():
    response = client.post("/api/v1/imei-check/request", json={"imei": "490154203237518"})
    assert response.status_code == 401


def test_free_tier_completes_for_valid_imei():
    headers = register_user(client)
    response = client.post(
        "/api/v1/imei-check/request", json={"imei": "490154203237518"}, headers=headers
    )
    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "completed"
    assert body["tier"] == "free"
    assert body["result"]["tier1"]["checksum_valid"] is True


def test_suspicious_imei_escalates_to_paid_tier():
    headers = register_user(client)
    response = client.post(
        "/api/v1/imei-check/request", json={"imei": "123456789012345"}, headers=headers
    )
    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "completed"
    assert body["tier"] == "paid"
    assert "tier2" in body["result"]


def test_force_paid_tier_even_when_free_check_passes():
    headers = register_user(client)
    response = client.post(
        "/api/v1/imei-check/request",
        json={"imei": "490154203237518", "force_paid_tier": True},
        headers=headers,
    )
    body = response.json()
    assert body["tier"] == "paid"
    assert "tier2" in body["result"]


def test_get_imei_check_is_scoped_to_owner():
    headers_a = register_user(client)
    headers_b = register_user(client)

    create_response = client.post(
        "/api/v1/imei-check/request", json={"imei": "490154203237518"}, headers=headers_a
    )
    check_id = create_response.json()["id"]

    own_response = client.get(f"/api/v1/imei-check/{check_id}", headers=headers_a)
    assert own_response.status_code == 200

    other_response = client.get(f"/api/v1/imei-check/{check_id}", headers=headers_b)
    assert other_response.status_code == 404
