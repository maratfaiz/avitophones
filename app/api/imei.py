from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db import get_db
from app.models import ImeiCheck, ImeiCheckTier, User
from app.schemas import ImeiCheckOut, ImeiCheckRequest
from app.tasks.imei import run_imei_check

router = APIRouter(prefix="/api/v1/imei-check", tags=["imei"])


@router.post("/request", response_model=ImeiCheckOut, status_code=202)
def request_imei_check(
    payload: ImeiCheckRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ImeiCheckOut:
    """Queues a two-tier IMEI check: a free heuristic runs first; a paid
    provider lookup follows automatically if that looks suspicious, or
    immediately if the caller opts in via force_paid_tier - subject to the
    hourly paid-tier budget (see app.services.imei_engine).
    """
    check = ImeiCheck(
        user_id=user.id,
        listing_id=payload.listing_id,
        imei=payload.imei,
        tier=ImeiCheckTier.paid.value if payload.force_paid_tier else ImeiCheckTier.free.value,
    )
    db.add(check)
    db.commit()
    db.refresh(check)

    run_imei_check.delay(check.id)
    # In eager-execution mode (tests, dev) the task above already committed
    # its own change through a separate session by the time .delay()
    # returns - refresh so the response reflects it instead of the stale
    # pre-task state. Under a real async worker this simply re-reads the
    # still-pending row, which is correct there too.
    db.refresh(check)

    return ImeiCheckOut.model_validate(check)


@router.get("/{check_id}", response_model=ImeiCheckOut)
def get_imei_check(
    check_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ImeiCheckOut:
    check = db.get(ImeiCheck, check_id)
    if check is None or check.user_id != user.id:
        raise HTTPException(status_code=404, detail="IMEI check not found")
    return ImeiCheckOut.model_validate(check)
