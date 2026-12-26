from datetime import datetime, timedelta, timezone
from pathlib import Path
import shutil

from sqlalchemy import select

from app.celery_app import celery_app
from app.config import get_settings
from app.database import SessionLocal
from app.models import ConversionJob, VideoAsset
from app.services.pipeline import run_conversion_pipeline
from app.storage import get_storage


@celery_app.task(
    name="app.tasks.video_tasks.process_conversion_job",
    bind=True,
    max_retries=2,
    default_retry_delay=30,
)
def process_conversion_job(self, job_id: str) -> str:
    """Long-running background worker task with automatic retry on transient failures."""
    db = SessionLocal()
    try:
        run_conversion_pipeline(db, job_id)
        return f"completed:{job_id}"
    except Exception as exc:
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc)
        raise
    finally:
        db.close()


@celery_app.task(name="app.tasks.video_tasks.cleanup_expired_assets")
def cleanup_expired_assets() -> dict:
    """Enforce retention policy by deleting expired outputs, uploads, and stale temp folders."""
    settings = get_settings()
    storage = get_storage()
    now = datetime.now(timezone.utc)
    removed_jobs = 0
    removed_videos = 0

    db = SessionLocal()
    try:
        expired_jobs = db.scalars(
            select(ConversionJob).where(
                ConversionJob.expires_at.is_not(None),
                ConversionJob.expires_at < now,
                ConversionJob.status == "completed",
            )
        ).all()

        for job in expired_jobs:
            for key in (
                job.output_storage_key,
                job.output_muted_storage_key,
                job.output_1080p_storage_key,
                job.preview_original_key,
                job.preview_anime_key,
            ):
                if key:
                    storage.delete(key)
            job.output_storage_key = None
            job.output_muted_storage_key = None
            job.output_1080p_storage_key = None
            job.preview_original_key = None
            job.preview_anime_key = None
            job.status = "expired"
            removed_jobs += 1

        expired_videos = db.scalars(
            select(VideoAsset).where(
                VideoAsset.expires_at.is_not(None),
                VideoAsset.expires_at < now,
                VideoAsset.deleted_at.is_(None),
            )
        ).all()

        for video in expired_videos:
            storage.delete(video.storage_key)
            video.deleted_at = now
            removed_videos += 1

        db.commit()
    finally:
        db.close()

    # Sweep orphaned local temp directories older than temp_file_retention_hours
    work_root = Path(settings.local_storage_root) / "work"
    swept_dirs = 0
    if work_root.exists():
        cutoff = now - timedelta(hours=settings.temp_file_retention_hours)
        for child in work_root.iterdir():
            if child.is_dir():
                mtime = datetime.fromtimestamp(child.stat().st_mtime, tz=timezone.utc)
                if mtime < cutoff:
                    shutil.rmtree(child, ignore_errors=True)
                    swept_dirs += 1

    return {
        "expired_jobs_cleaned": removed_jobs,
        "expired_videos_cleaned": removed_videos,
        "temp_dirs_swept": swept_dirs,
    }
