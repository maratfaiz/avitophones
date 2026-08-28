from __future__ import annotations

import logging

from app.db import SessionLocal
from app.models import Listing
from app.services.evaluation import evaluate_listing
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.checks.check_listing")
def check_listing(listing_id: int) -> int | None:
    """Runs OCR/IMEI/iCloud checks plus scoring/profit for one listing and
    persists the result to `listing_checks`. Enqueued once per listing right
    after it's saved by the collection pipeline.
    """
    db = SessionLocal()
    try:
        listing = db.get(Listing, listing_id)
        if listing is None:
            logger.warning("listing %s not found for checks", listing_id)
            return None
        check = evaluate_listing(db, listing)
        db.commit()
        return check.score
    finally:
        db.close()
