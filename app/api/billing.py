from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db import get_db
from app.models import Subscription, SubscriptionPlan, SubscriptionStatus, User
from app.schemas import BillingStatusOut, BillingWebhookPayload
from app.services.billing import get_billing_provider

router = APIRouter(prefix="/api/v1/billing", tags=["billing"])


@router.get("/status", response_model=BillingStatusOut)
def get_billing_status(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> BillingStatusOut:
    subscription = db.execute(select(Subscription).where(Subscription.user_id == user.id)).scalar_one_or_none()
    if subscription is None:
        return BillingStatusOut(plan=SubscriptionPlan.free.value, status=SubscriptionStatus.active.value)
    return BillingStatusOut(
        plan=subscription.plan,
        status=subscription.status,
        current_period_end=subscription.current_period_end,
    )


@router.post("/webhook", status_code=200)
def billing_webhook(payload: BillingWebhookPayload, db: Session = Depends(get_db)) -> dict[str, str]:
    """Generic billing-provider webhook receiver, abstracted behind
    BillingProvider so swapping in Stripe/Paddle/ЮKassa later only means
    implementing a new provider, not rewriting this endpoint."""
    event = get_billing_provider().parse_webhook(payload.model_dump())

    subscription = db.execute(select(Subscription).where(Subscription.user_id == event.user_id)).scalar_one_or_none()
    if subscription is None:
        subscription = Subscription(user_id=event.user_id)
        db.add(subscription)

    if event.plan is not None:
        subscription.plan = event.plan
    if event.status is not None:
        subscription.status = event.status
    if payload.current_period_end is not None:
        subscription.current_period_end = payload.current_period_end

    db.commit()
    return {"status": "ok"}
