from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db import get_db
from app.models import Alert, AlertChannel, SavedFilter, User
from app.schemas import NotificationSubscriptionOut, SubscribeNotificationRequest

router = APIRouter(prefix="/api/v1", tags=["notifications"])


@router.post("/subscribe-notifications", response_model=NotificationSubscriptionOut, status_code=201)
def subscribe_notifications(
    payload: SubscribeNotificationRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> NotificationSubscriptionOut:
    """Binds a Telegram/email destination to a saved filter, so a background
    job can alert the user about new matching listings. Requires explicit
    consent (FZ-152/GDPR) - validated on the request schema.
    """
    saved_filter = db.get(SavedFilter, payload.filter_id)
    if saved_filter is None or saved_filter.user_id != user.id:
        raise HTTPException(status_code=404, detail="Filter not found")

    try:
        channel = AlertChannel(payload.channel)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Unsupported notification channel") from exc

    alert = Alert(
        filter_id=saved_filter.id,
        user_id=user.id,
        channel=channel.value,
        destination=payload.destination,
        consent=True,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


@router.get("/subscribe-notifications", response_model=list[NotificationSubscriptionOut])
def list_notification_subscriptions(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.execute(select(Alert).where(Alert.user_id == user.id)).scalars().all()


@router.delete("/subscribe-notifications/{subscription_id}", status_code=204)
def delete_notification_subscription(
    subscription_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> Response:
    alert = db.get(Alert, subscription_id)
    if alert is None or alert.user_id != user.id:
        raise HTTPException(status_code=404, detail="Subscription not found")
    db.delete(alert)
    db.commit()
    return Response(status_code=204)
