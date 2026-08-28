"""Seeds demo data for local/dev use: an admin and a regular user, plus a
batch of mock listings (already scored) across a few cities.

Run after migrations are applied:

    alembic upgrade head
    python -m scripts.seed
"""

from __future__ import annotations

from sqlalchemy import select

from app.collectors.mock_provider import MockProvider
from app.db import SessionLocal
from app.models import User, UserRole
from app.schemas import SearchRequest
from app.services.auth import hash_password
from app.services.dedup import upsert_listing
from app.services.evaluation import evaluate_listing

ADMIN_EMAIL = "admin@phonescout.dev"
DEMO_EMAIL = "demo@phonescout.dev"


def _ensure_user(db, email: str, name: str, password: str, role: str) -> None:
    existing = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if existing is not None:
        return
    db.add(User(email=email, name=name, password_hash=hash_password(password), role=role))


def seed() -> None:
    db = SessionLocal()
    try:
        _ensure_user(db, ADMIN_EMAIL, "Admin", "admin12345", UserRole.admin.value)
        _ensure_user(db, DEMO_EMAIL, "Demo User", "demo12345", UserRole.user.value)
        db.commit()

        provider = MockProvider()
        created = 0
        for city in ["Москва", "Санкт-Петербург", "Екатеринбург"]:
            for raw in provider.search(SearchRequest(city=city, limit=15)):
                listing, _ = upsert_listing(db, raw)
                db.commit()
                evaluate_listing(db, listing)
                db.commit()
                created += 1

        print(f"Seed complete: users {ADMIN_EMAIL} / {DEMO_EMAIL} (passwords above), {created} listings.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
