from __future__ import annotations

from celery import Celery

from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "avitophones",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)
celery_app.conf.update(
    task_always_eager=settings.celery_task_always_eager,
    task_eager_propagates=True,
    timezone="UTC",
    # Needed so a standalone `celery worker`/`celery beat` process (which
    # only imports this module) also registers the task functions below -
    # the API process registers them naturally via its own import chain.
    imports=("app.tasks.collect", "app.tasks.checks", "app.tasks.imei", "app.tasks.notifications"),
    beat_schedule={
        "collect-active-filters": {
            "task": "app.tasks.collect.dispatch_active_filters",
            "schedule": settings.collection_interval_seconds,
        },
        "check-notification-subscriptions": {
            "task": "app.tasks.notifications.dispatch_notifications",
            "schedule": settings.notification_check_interval_seconds,
        },
    },
)
