from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_id
from app.db import get_db
from app.models import SavedFilter
from app.schemas import SavedFilterCreate, SavedFilterOut, SavedFilterUpdate

router = APIRouter(prefix="/api/filters", tags=["filters"])


def _get_owned_filter(db: Session, filter_id: int, user_id: str) -> SavedFilter:
    saved_filter = db.get(SavedFilter, filter_id)
    if saved_filter is None or saved_filter.user_id != user_id:
        raise HTTPException(status_code=404, detail="Filter not found")
    return saved_filter


@router.get("", response_model=list[SavedFilterOut])
def list_filters(db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)):
    return db.execute(select(SavedFilter).where(SavedFilter.user_id == user_id)).scalars().all()


@router.post("", response_model=SavedFilterOut, status_code=201)
def create_filter(
    payload: SavedFilterCreate,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    saved_filter = SavedFilter(
        user_id=user_id,
        name=payload.name,
        params=payload.params.model_dump(mode="json"),
    )
    db.add(saved_filter)
    db.commit()
    db.refresh(saved_filter)
    return saved_filter


@router.get("/{filter_id}", response_model=SavedFilterOut)
def get_filter(filter_id: int, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)):
    return _get_owned_filter(db, filter_id, user_id)


@router.put("/{filter_id}", response_model=SavedFilterOut)
def update_filter(
    filter_id: int,
    payload: SavedFilterUpdate,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    saved_filter = _get_owned_filter(db, filter_id, user_id)
    if payload.name is not None:
        saved_filter.name = payload.name
    if payload.params is not None:
        saved_filter.params = payload.params.model_dump(mode="json")
    if payload.is_active is not None:
        saved_filter.is_active = payload.is_active
    db.commit()
    db.refresh(saved_filter)
    return saved_filter


@router.delete("/{filter_id}", status_code=204)
def delete_filter(
    filter_id: int, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)
) -> Response:
    saved_filter = _get_owned_filter(db, filter_id, user_id)
    db.delete(saved_filter)
    db.commit()
    return Response(status_code=204)
