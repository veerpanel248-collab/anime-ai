from celery import Celery
from celery.schedules import crontab

from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "anime_ai",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.tasks.video_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_time_limit=60 * 60,        # 1 hour hard limit for long 4K jobs
    task_soft_time_limit=55 * 60,   # graceful cleanup window
    beat_schedule={
        "cleanup-expired-videos-hourly": {
            "task": "app.tasks.video_tasks.cleanup_expired_assets",
            "schedule": crontab(minute=15),
        },
    },
)
