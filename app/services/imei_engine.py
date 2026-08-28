from __future__ import annotations

import datetime as dt

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import ImeiCheck, ImeiCheckTier

settings = get_settings()


def luhn_valid(imei: str) -> bool:
    """The IMEI's own check-digit algorithm (Luhn) - a real IMEI always
    passes it, so a failure is a strong signal the number is fake/mistyped
    without needing to call any external service."""
    digits = [int(d) for d in imei if d.isdigit()]
    if len(digits) != 15:
        return False

    total = 0
    for i, digit in enumerate(reversed(digits)):
        if i % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


def tier1_heuristic_check(imei: str) -> dict:
    """Free, instant tier-1 check: format + Luhn checksum. No external
    calls, no cost."""
    format_valid = len(imei) == 15 and imei.isdigit()
    return {
        "format_valid": format_valid,
        "checksum_valid": luhn_valid(imei) if format_valid else False,
    }


def paid_calls_in_last_hour(db: Session) -> int:
    cutoff = dt.datetime.now(dt.UTC) - dt.timedelta(hours=1)
    return db.execute(
        select(func.count())
        .select_from(ImeiCheck)
        .where(
            ImeiCheck.tier == ImeiCheckTier.paid.value,
            ImeiCheck.completed_at.is_not(None),
            ImeiCheck.completed_at >= cutoff,
        )
    ).scalar_one()


def is_paid_tier_rate_limited(db: Session) -> bool:
    """Cost control: caps paid tier-2 lookups per hour (config
    IMEI_REQUESTS_PER_HOUR) so a burst of requests can't blow the budget."""
    return paid_calls_in_last_hour(db) >= settings.imei_requests_per_hour
