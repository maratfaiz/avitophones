from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db import get_db
from app.models import Alert, CollectionJob, ImeiCheck, JobStatus, Listing, ListingStatus, User
from app.schemas import AdminStatsOut, AdminUserOut
from app.services.price_engine import compute_price_engine, export_csv

router = APIRouter(prefix="/api/v1/admin", tags=["admin"], dependencies=[Depends(require_admin)])


@router.get("/users", response_model=list[AdminUserOut])
def list_users(
    db: Session = Depends(get_db),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
):
    stmt = select(User).order_by(User.id).offset((page - 1) * page_size).limit(page_size)
    return db.execute(stmt).scalars().all()


@router.get("/stats", response_model=AdminStatsOut)
def get_stats(db: Session = Depends(get_db)) -> AdminStatsOut:
    return AdminStatsOut(
        users_total=db.execute(select(func.count()).select_from(User)).scalar_one(),
        listings_total=db.execute(select(func.count()).select_from(Listing)).scalar_one(),
        listings_active=db.execute(
            select(func.count()).select_from(Listing).where(Listing.status == ListingStatus.active.value)
        ).scalar_one(),
        collection_jobs_pending=db.execute(
            select(func.count()).select_from(CollectionJob).where(CollectionJob.status == JobStatus.pending.value)
        ).scalar_one(),
        imei_checks_pending=db.execute(
            select(func.count()).select_from(ImeiCheck).where(ImeiCheck.status == "pending")
        ).scalar_one(),
        alerts_active=db.execute(
            select(func.count()).select_from(Alert).where(Alert.is_active.is_(True))
        ).scalar_one(),
    )


@router.get("/listings/export.csv", response_class=PlainTextResponse)
def export_listings_csv(
    db: Session = Depends(get_db),
    limit: int = Query(default=500, ge=1, le=5000),
) -> str:
    """Batch Price Engine export for the admin panel: deal/liquidity score
    and every price metric, one row per listing."""
    listings = db.execute(select(Listing).order_by(Listing.id).limit(limit)).scalars().all()
    rows = [(listing, compute_price_engine(db, listing)) for listing in listings]
    return export_csv(rows)
