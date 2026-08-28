from fastapi.testclient import TestClient

from app.main import app
from tests.helpers import register_user

client = TestClient(app)


def test_register_returns_token_and_user():
    response = client.post(
        "/api/v1/user/register",
        json={"name": "Ilya", "email": "ilya@example.com", "password": "secret123"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["access_token"]
    assert body["user"]["email"] == "ilya@example.com"
    assert body["user"]["role"] == "user"


def test_register_rejects_duplicate_email():
    client.post("/api/v1/user/register", json={"name": "A", "email": "dup@example.com", "password": "secret123"})
    response = client.post(
        "/api/v1/user/register", json={"name": "B", "email": "dup@example.com", "password": "secret123"}
    )
    assert response.status_code == 409


def test_login_with_correct_credentials():
    client.post("/api/v1/user/register", json={"name": "A", "email": "login@example.com", "password": "secret123"})
    response = client.post("/api/v1/user/login", json={"email": "login@example.com", "password": "secret123"})
    assert response.status_code == 200
    assert response.json()["access_token"]


def test_login_with_wrong_password_returns_401():
    client.post("/api/v1/user/register", json={"name": "A", "email": "wrong@example.com", "password": "secret123"})
    response = client.post("/api/v1/user/login", json={"email": "wrong@example.com", "password": "nope"})
    assert response.status_code == 401


def test_get_me_requires_token():
    response = client.get("/api/v1/user")
    assert response.status_code == 401


def test_get_me_returns_current_user():
    headers = register_user(client, email="me@example.com")
    response = client.get("/api/v1/user", headers=headers)
    assert response.status_code == 200
    assert response.json()["email"] == "me@example.com"


def test_update_settings():
    headers = register_user(client)
    response = client.put(
        "/api/v1/user/settings",
        json={"default_city": "Казань", "notify_telegram_enabled": True},
        headers=headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["default_city"] == "Казань"
    assert body["notify_telegram_enabled"] is True
