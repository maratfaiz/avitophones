from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_id
from app.db import get_db
from app.models import CollectionJob, JobStatus
from app.schemas import JobStatusResponse, SearchJobResponse, SearchRequest
from app.tasks.collect import run_collection_job

router = APIRouter(prefix="/api/search", tags=["search"])


@router.post("", response_model=SearchJobResponse, status_code=202)
def start_search(
    payload: SearchRequest,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> SearchJobResponse:
    """Kicks off an asynchronous search against the configured listing
    provider for the given filters. Returns a job id immediately; poll
    GET /api/search/{job_id} for status, then GET /api/listings for results.
    """
    job = CollectionJob(
        user_id=user_id,
        params=payload.model_dump(mode="json"),
        status=JobStatus.pending.value,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    run_collection_job.delay(job.id)

    return SearchJobResponse(job_id=job.id, status=job.status)


@router.get("/{job_id}", response_model=JobStatusResponse)
def get_search_status(job_id: str, db: Session = Depends(get_db)) -> JobStatusResponse:
    job = db.get(CollectionJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Search job not found")

    return JobStatusResponse(
        job_id=job.id,
        status=job.status,
        result_count=job.result_count,
        error=job.error,
        created_at=job.created_at,
        started_at=job.started_at,
        finished_at=job.finished_at,
    )
