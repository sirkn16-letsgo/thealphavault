"""Celery app + beat schedule."""
from celery import Celery
from celery.schedules import schedule

from app.config import settings

celery_app = Celery(
    "predmarket",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.tasks.health_check",
        "app.tasks.performance_snapshot",
        "app.tasks.settlement",
        "app.tasks.chain_watcher",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
)

celery_app.conf.beat_schedule = {
    "health-check-bots": {
        "task": "app.tasks.health_check.ping_all_bots",
        "schedule": schedule(30.0),
    },
    "performance-snapshot": {
        "task": "app.tasks.performance_snapshot.snapshot_all_vaults",
        "schedule": schedule(900.0),  # 15 minutes
    },
    "settle-fees-daily": {
        "task": "app.tasks.settlement.settle_due_vaults",
        "schedule": schedule(3600.0 * 24),  # daily; settlement task itself filters by period
    },
    "chain-watcher-scan": {
        "task": "app.tasks.chain_watcher.scan_chain",
        "schedule": schedule(20.0),  # every 20 seconds; Polygon ~2s blocks, gives ample headroom
    },
}
