from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.config import get_settings

settings = get_settings()


@dataclass
class BillingEvent:
    user_id: int
    plan: str | None
    status: str | None


class BillingProvider(Protocol):
    """Strategy interface so a real payment processor (Stripe, Paddle,
    ЮKassa, ...) can be plugged in later without touching the webhook
    endpoint or the Subscription model."""

    def parse_webhook(self, payload: dict) -> BillingEvent: ...


class NullBillingProvider:
    """Placeholder provider: trusts the webhook payload's own
    user_id/plan/status fields as-is. A real provider would instead verify
    the request signature and map its own event schema onto BillingEvent.
    """

    def parse_webhook(self, payload: dict) -> BillingEvent:
        return BillingEvent(
            user_id=payload["user_id"],
            plan=payload.get("plan"),
            status=payload.get("status"),
        )


def get_billing_provider() -> BillingProvider:
    return NullBillingProvider()
