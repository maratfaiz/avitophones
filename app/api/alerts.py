from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_id
from app.db import get_db
from app.models import Alert, AlertChannel, SavedFilter
from app.schemas import AlertCreate, AlertOut

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.post("", response_model=AlertOut, status_code=201)
def create_alert(
    payload: AlertCreate,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    saved_filter = db.get(SavedFilter, payload.filter_id)
    if saved_filter is None or saved_filter.user_id != user_id:
        raise HTTPException(status_code=404, detail="Filter not found")

    try:
        channel = AlertChannel(payload.channel)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Unsupported alert channel") from exc

    alert = Alert(
        filter_id=saved_filter.id,
        user_id=user_id,
        channel=channel.value,
        destination=payload.destination,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


@router.get("", response_model=list[AlertOut])
def list_alerts(db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)):
    return db.execute(select(Alert).where(Alert.user_id == user_id)).scalars().all()


@router.delete("/{alert_id}", status_code=204)
def delete_alert(
    alert_id: int, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)
) -> Response:
    alert = db.get(Alert, alert_id)
    if alert is None or alert.user_id != user_id:
        raise HTTPException(status_code=404, detail="Alert not found")
    db.delete(alert)
    db.commit()
    return Response(status_code=204)
