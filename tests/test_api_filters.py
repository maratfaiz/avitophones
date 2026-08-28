from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
HEADERS = {"X-User-Id": "user-1"}


def test_create_list_update_delete_filter():
    create_response = client.post(
        "/api/filters",
        json={"name": "iPhone 13 Moscow", "params": {"city": "Москва", "model": "iPhone 13", "limit": 50}},
        headers=HEADERS,
    )
    assert create_response.status_code == 201
    filter_id = create_response.json()["id"]

    list_response = client.get("/api/filters", headers=HEADERS)
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1

    update_response = client.put(f"/api/filters/{filter_id}", json={"name": "Updated name"}, headers=HEADERS)
    assert update_response.status_code == 200
    assert update_response.json()["name"] == "Updated name"

    delete_response = client.delete(f"/api/filters/{filter_id}", headers=HEADERS)
    assert delete_response.status_code == 204

    get_response = client.get(f"/api/filters/{filter_id}", headers=HEADERS)
    assert get_response.status_code == 404


def test_filters_are_scoped_per_user():
    client.post("/api/filters", json={"name": "mine", "params": {}}, headers={"X-User-Id": "user-a"})
    response = client.get("/api/filters", headers={"X-User-Id": "user-b"})
    assert response.json() == []
