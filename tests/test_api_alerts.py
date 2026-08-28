from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
HEADERS = {"X-User-Id": "user-1"}


def test_create_alert_requires_existing_filter():
    response = client.post(
        "/api/alerts",
        json={"filter_id": 9999, "channel": "email", "destination": "a@example.com"},
        headers=HEADERS,
    )
    assert response.status_code == 404


def test_create_and_list_alert():
    filter_response = client.post("/api/filters", json={"name": "f1", "params": {}}, headers=HEADERS)
    filter_id = filter_response.json()["id"]

    alert_response = client.post(
        "/api/alerts",
        json={"filter_id": filter_id, "channel": "telegram", "destination": "@myhandle"},
        headers=HEADERS,
    )
    assert alert_response.status_code == 201

    list_response = client.get("/api/alerts", headers=HEADERS)
    assert len(list_response.json()) == 1


def test_create_alert_rejects_unknown_channel():
    filter_response = client.post("/api/filters", json={"name": "f2", "params": {}}, headers=HEADERS)
    filter_id = filter_response.json()["id"]

    response = client.post(
        "/api/alerts",
        json={"filter_id": filter_id, "channel": "sms", "destination": "123"},
        headers=HEADERS,
    )
    assert response.status_code == 422
