from __future__ import annotations

import datetime as dt
import logging

from sqlalchemy import select

from app.collectors import get_provider
from app.db import SessionLocal
from app.models import CollectionJob, JobStatus, SavedFilter
from app.schemas import SearchRequest
from app.services.dedup import upsert_listing
from app.services.search_cache import get_cached_search, set_cached_search
from app.tasks.celery_app import celery_app
from app.tasks.checks import check_listing

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.collect.run_collection_job")
def run_collection_job(job_id: str) -> int:
    """Runs one collection job: fetches listings from the configured
    provider, upserts each into the DB (deduplicated by avito_id) and
    enqueues an async quality check per listing.
    """
    db = SessionLocal()
    try:
        job = db.get(CollectionJob, job_id)
        if job is None:
            logger.warning("collection job %s not found", job_id)
            return 0

        job.status = JobStatus.running.value
        job.started_at = dt.datetime.now(dt.UTC)
        db.commit()

        try:
            params = SearchRequest(**job.params)
            provider = get_provider()
            provider_name = type(provider).__name__

            raw_listings = get_cached_search(provider_name, params)
            if raw_listings is None:
                raw_listings = provider.search(params)
                set_cached_search(provider_name, params, raw_listings)

            saved = 0
            for raw in raw_listings:
                listing, _created = upsert_listing(db, raw)
                db.commit()
                check_listing.delay(listing.id)
                saved += 1

            job.status = JobStatus.completed.value
            job.result_count = saved
        except Exception as exc:  # pragma: no cover - defensive path
            db.rollback()
            job.status = JobStatus.failed.value
            job.error = str(exc)
            logger.exception("collection job %s failed", job_id)
        finally:
            job.finished_at = dt.datetime.now(dt.UTC)
            db.commit()

        return job.result_count
    finally:
        db.close()


@celery_app.task(name="app.tasks.collect.dispatch_active_filters")
def dispatch_active_filters() -> int:
    """Celery-beat entry point (runs every `collection_interval_seconds`):
    turns every active saved filter into a fresh collection job."""
    db = SessionLocal()
    try:
        filters = db.execute(select(SavedFilter).where(SavedFilter.is_active.is_(True))).scalars().all()
        dispatched = 0
        for saved_filter in filters:
            job = CollectionJob(user_id=saved_filter.user_id, params=saved_filter.params)
            db.add(job)
            db.commit()
            run_collection_job.delay(job.id)
            dispatched += 1
        return dispatched
    finally:
        db.close()
