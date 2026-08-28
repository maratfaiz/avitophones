from __future__ import annotations

import datetime as dt
import logging

from app.db import SessionLocal
from app.imei_providers import get_imei_provider
from app.models import ImeiCheck, ImeiCheckStatus, ImeiCheckTier
from app.services.imei_engine import is_paid_tier_rate_limited, tier1_heuristic_check
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, name="app.tasks.imei.run_imei_check", max_retries=5)
def run_imei_check(self, check_id: int) -> str | None:
    """Two-tier IMEI verification:
    1. Free heuristic (format + Luhn checksum) - always runs, no cost.
    2. Paid provider lookup - only when the user opted in (force_paid_tier)
       or the free check itself looks suspicious, and only while under the
       configured hourly budget; otherwise the task retries with backoff.
    """
    db = SessionLocal()
    try:
        check = db.get(ImeiCheck, check_id)
        if check is None:
            logger.warning("imei check %s not found", check_id)
            return None

        heuristic = tier1_heuristic_check(check.imei)
        wants_paid_tier = check.tier == ImeiCheckTier.paid.value

        if not wants_paid_tier and heuristic["checksum_valid"]:
            check.result = {"tier1": heuristic}
            check.status = ImeiCheckStatus.completed.value
            check.completed_at = dt.datetime.now(dt.UTC)
            db.commit()
            return check.status

        if is_paid_tier_rate_limited(db):
            raise self.retry(countdown=60, max_retries=5)

        try:
            provider = get_imei_provider()
            paid_result = provider.check(check.imei)
            check.tier = ImeiCheckTier.paid.value
            check.result = {"tier1": heuristic, "tier2": paid_result}
            check.status = ImeiCheckStatus.completed.value
            check.completed_at = dt.datetime.now(dt.UTC)
        except Exception as exc:  # pragma: no cover - defensive path
            check.status = ImeiCheckStatus.failed.value
            check.error = str(exc)
            logger.exception("imei check %s paid-tier lookup failed", check_id)

        db.commit()
        return check.status
    finally:
        db.close()
