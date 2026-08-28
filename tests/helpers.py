from __future__ import annotations

import itertools

from fastapi.testclient import TestClient

_counter = itertools.count()


def register_user(client: TestClient, email: str | None = None, password: str = "secret123") -> dict:
    """Registers a fresh user and returns Authorization headers for it."""
    email = email or f"user{next(_counter)}@example.com"
    response = client.post(
        "/api/v1/user/register",
        json={"name": "Test User", "email": email, "password": password},
    )
    assert response.status_code == 201, response.text
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
