from fastapi.testclient import TestClient

from app.main import app
from tests.helpers import register_user

client = TestClient(app)


def _create_filter(headers) -> int:
    response = client.post("/api/v1/filters", json={"name": "f1", "params": {}}, headers=headers)
    return response.json()["id"]


def test_subscribe_requires_existing_filter():
    headers = register_user(client)
    response = client.post(
        "/api/v1/subscribe-notifications",
        json={"filter_id": 9999, "channel": "email", "destination": "a@example.com", "consent": True},
        headers=headers,
    )
    assert response.status_code == 404


def test_subscribe_requires_consent():
    headers = register_user(client)
    filter_id = _create_filter(headers)

    response = client.post(
        "/api/v1/subscribe-notifications",
        json={"filter_id": filter_id, "channel": "telegram", "destination": "@buyer", "consent": False},
        headers=headers,
    )
    assert response.status_code == 422


def test_subscribe_and_list_and_delete():
    headers = register_user(client)
    filter_id = _create_filter(headers)

    create_response = client.post(
        "/api/v1/subscribe-notifications",
        json={"filter_id": filter_id, "channel": "telegram", "destination": "@buyer", "consent": True},
        headers=headers,
    )
    assert create_response.status_code == 201
    subscription_id = create_response.json()["id"]

    list_response = client.get("/api/v1/subscribe-notifications", headers=headers)
    assert len(list_response.json()) == 1

    delete_response = client.delete(f"/api/v1/subscribe-notifications/{subscription_id}", headers=headers)
    assert delete_response.status_code == 204


def test_subscribe_rejects_unknown_channel():
    headers = register_user(client)
    filter_id = _create_filter(headers)

    response = client.post(
        "/api/v1/subscribe-notifications",
        json={"filter_id": filter_id, "channel": "sms", "destination": "123", "consent": True},
        headers=headers,
    )
    assert response.status_code == 422
