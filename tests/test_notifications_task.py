import datetime as dt
from decimal import Decimal

from app.models import Alert, Listing, ListingStatus, SavedFilter, User
from app.services.auth import hash_password
from app.tasks.notifications import dispatch_notifications


def _make_user(db_session) -> User:
    user = User(email="notify@example.com", password_hash=hash_password("secret123"))
    db_session.add(user)
    db_session.flush()
    return user


def test_dispatch_notifications_sends_for_new_matching_listing(db_session):
    user = _make_user(db_session)
    saved_filter = SavedFilter(
        user_id=user.id,
        name="iPhone Moscow",
        params={"city": "Москва", "model": "iPhone 13", "limit": 50},
    )
    db_session.add(saved_filter)
    db_session.flush()

    old_time = dt.datetime.now(dt.UTC) - dt.timedelta(hours=2)
    alert = Alert(
        filter_id=saved_filter.id,
        user_id=user.id,
        channel="telegram",
        destination="@buyer",
        consent=True,
        is_active=True,
        last_notified_at=old_time,
    )
    db_session.add(alert)

    db_session.add(
        Listing(
            avito_id="new1",
            url="https://example.com",
            title="iPhone 13 128GB",
            price=Decimal("30000"),
            model="iPhone 13",
            city="Москва",
            status=ListingStatus.active.value,
            scraped_at=dt.datetime.now(dt.UTC),
        )
    )
    db_session.commit()

    sent = dispatch_notifications()

    assert sent == 1
    db_session.refresh(alert)
    refreshed = alert.last_notified_at
    if refreshed.tzinfo is None:
        refreshed = refreshed.replace(tzinfo=dt.UTC)
    assert refreshed > old_time


def test_dispatch_notifications_skips_without_consent(db_session):
    user = _make_user(db_session)
    saved_filter = SavedFilter(user_id=user.id, name="f", params={"limit": 10})
    db_session.add(saved_filter)
    db_session.flush()

    db_session.add(
        Alert(
            filter_id=saved_filter.id,
            user_id=user.id,
            channel="telegram",
            destination="@buyer",
            consent=False,
            is_active=True,
        )
    )
    db_session.add(
        Listing(
            avito_id="new2",
            url="https://example.com",
            title="iPhone 13",
            price=Decimal("30000"),
            model="iPhone 13",
            status=ListingStatus.active.value,
            scraped_at=dt.datetime.now(dt.UTC),
        )
    )
    db_session.commit()

    assert dispatch_notifications() == 0


def test_dispatch_notifications_noop_with_no_alerts(db_session):
    assert dispatch_notifications() == 0
