from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.models import User
from tests.helpers import register_user

client = TestClient(app)


def _promote_to_admin(db_session, headers) -> None:
    me = client.get("/api/v1/user", headers=headers).json()
    user = db_session.get(User, me["id"])
    user.role = "admin"
    db_session.commit()


def test_admin_endpoints_require_admin_role(db_session):
    headers = register_user(client)
    response = client.get("/api/v1/admin/users", headers=headers)
    assert response.status_code == 403


def test_admin_endpoints_require_auth():
    response = client.get("/api/v1/admin/users")
    assert response.status_code == 401


def test_admin_can_list_users_and_see_stats(db_session):
    headers = register_user(client)
    _promote_to_admin(db_session, headers)

    users_response = client.get("/api/v1/admin/users", headers=headers)
    assert users_response.status_code == 200
    assert len(users_response.json()) >= 1

    stats_response = client.get("/api/v1/admin/stats", headers=headers)
    assert stats_response.status_code == 200
    body = stats_response.json()
    assert body["users_total"] >= 1


def test_admin_csv_export(db_session):
    headers = register_user(client)
    _promote_to_admin(db_session, headers)

    response = client.get("/api/v1/admin/listings/export.csv", headers=headers)
    assert response.status_code == 200
    assert "listing_id" in response.text


def test_no_users_are_admin_by_default(db_session):
    users = db_session.execute(select(User)).scalars().all()
    assert all(u.role == "user" for u in users)
