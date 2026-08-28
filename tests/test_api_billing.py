from fastapi.testclient import TestClient

from app.main import app
from tests.helpers import register_user

client = TestClient(app)


def test_billing_status_requires_auth():
    response = client.get("/api/v1/billing/status")
    assert response.status_code == 401


def test_default_billing_status_is_free():
    headers = register_user(client)
    response = client.get("/api/v1/billing/status", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["plan"] == "free"
    assert body["status"] == "active"


def test_webhook_updates_subscription():
    headers = register_user(client)
    me = client.get("/api/v1/user", headers=headers).json()

    webhook_response = client.post(
        "/api/v1/billing/webhook",
        json={"type": "subscription.updated", "user_id": me["id"], "plan": "pro", "status": "active"},
    )
    assert webhook_response.status_code == 200

    status_response = client.get("/api/v1/billing/status", headers=headers)
    body = status_response.json()
    assert body["plan"] == "pro"
    assert body["status"] == "active"
