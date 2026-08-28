from __future__ import annotations

import datetime as dt
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import Alert, Listing, ListingStatus, SavedFilter
from app.schemas import SearchRequest
from app.services.notification_sender import get_notification_sender
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


def _find_new_matches(db: Session, saved_filter: SavedFilter, since: dt.datetime) -> list[Listing]:
    params = SearchRequest(**saved_filter.params)
    stmt = select(Listing).where(
        Listing.status == ListingStatus.active.value,
        Listing.scraped_at > since,
    )
    if params.city:
        stmt = stmt.where(Listing.city == params.city)
    if params.model:
        stmt = stmt.where(Listing.model == params.model)
    if params.storage_gb:
        stmt = stmt.where(Listing.storage_gb == params.storage_gb)
    if params.price_min is not None:
        stmt = stmt.where(Listing.price >= params.price_min)
    if params.price_max is not None:
        stmt = stmt.where(Listing.price <= params.price_max)
    return list(db.execute(stmt.order_by(Listing.scraped_at.desc()).limit(20)).scalars().all())


@celery_app.task(name="app.tasks.notifications.dispatch_notifications")
def dispatch_notifications() -> int:
    """Celery-beat entry point (every NOTIFICATION_CHECK_INTERVAL_SECONDS):
    for every active, consented notification subscription, finds listings
    that newly match its saved filter and sends a summary via the
    subscribed channel (Telegram/email)."""
    db = SessionLocal()
    notified = 0
    try:
        alerts = db.execute(
            select(Alert).where(Alert.is_active.is_(True), Alert.consent.is_(True))
        ).scalars().all()

        for alert in alerts:
            saved_filter = db.get(SavedFilter, alert.filter_id)
            if saved_filter is None or not saved_filter.is_active:
                continue

            since = alert.last_notified_at or alert.created_at
            matches = _find_new_matches(db, saved_filter, since)
            if not matches:
                continue

            message = (
                f"«{saved_filter.name}»: найдено {len(matches)} новых объявлений. "
                f"Первое: {matches[0].title} — {matches[0].price} {matches[0].currency}"
            )
            try:
                get_notification_sender(alert.channel).send(alert.destination, message)
                notified += 1
            except Exception:  # pragma: no cover - defensive path
                logger.exception("failed to send notification for alert %s", alert.id)
                continue

            alert.last_notified_at = dt.datetime.now(dt.UTC)
            db.commit()

        return notified
    finally:
        db.close()
