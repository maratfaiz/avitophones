from fastapi.testclient import TestClient

from app.main import app
from tests.helpers import register_user

client = TestClient(app)


def test_create_list_update_delete_filter():
    headers = register_user(client)

    create_response = client.post(
        "/api/v1/filters",
        json={"name": "iPhone 13 Moscow", "params": {"city": "Москва", "model": "iPhone 13", "limit": 50}},
        headers=headers,
    )
    assert create_response.status_code == 201
    filter_id = create_response.json()["id"]

    list_response = client.get("/api/v1/filters", headers=headers)
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1

    update_response = client.put(f"/api/v1/filters/{filter_id}", json={"name": "Updated name"}, headers=headers)
    assert update_response.status_code == 200
    assert update_response.json()["name"] == "Updated name"

    delete_response = client.delete(f"/api/v1/filters/{filter_id}", headers=headers)
    assert delete_response.status_code == 204

    get_response = client.get(f"/api/v1/filters/{filter_id}", headers=headers)
    assert get_response.status_code == 404


def test_filters_are_scoped_per_user():
    headers_a = register_user(client)
    headers_b = register_user(client)

    client.post("/api/v1/filters", json={"name": "mine", "params": {}}, headers=headers_a)
    response = client.get("/api/v1/filters", headers=headers_b)
    assert response.json() == []


def test_filters_require_authentication():
    response = client.get("/api/v1/filters")
    assert response.status_code == 401
