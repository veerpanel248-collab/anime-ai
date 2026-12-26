import asyncio
import json
import random

from fastapi import APIRouter, BackgroundTasks, Cookie, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import SessionLocal, get_db
from app.models import ConversionJob, User, VideoAsset
from app.schemas import ConversionJobResponse, CreateJobRequest
from app.security import AUTH_COOKIE_NAME, decode_access_token, get_current_user
from app.services.billing import (
    calculate_credits_required,
    debit_credits,
    get_plan_limits,
    reset_monthly_usage_if_due,
)
from app.services.pipeline import run_conversion_pipeline
from app.storage import get_storage
from app.styles import RESOLUTION_MAP, get_style
from app.tasks.video_tasks import process_conversion_job

router = APIRouter(prefix="/jobs", tags=["Conversion Jobs"])


def serialize_job(job: ConversionJob, db: Session) -> ConversionJobResponse:
    storage = get_storage()
    style = get_style(job.style_id)
    video = db.get(VideoAsset, job.video_id)

    download_urls: dict[str, str] = {}
    if job.status == "completed":
        base_name = f"anime-ai-{job.style_id}-{job.id[:6]}"
        if job.output_storage_key:
            download_urls["main"] = storage.get_signed_url(
                job.output_storage_key,
                filename=f"{base_name}-{job.target_resolution}.mp4",
                download=True,
            )
        if job.output_muted_storage_key:
            download_urls["no_audio"] = storage.get_signed_url(
                job.output_muted_storage_key,
                filename=f"{base_name}-{job.target_resolution}-no-audio.mp4",
                download=True,
            )
        if job.output_1080p_storage_key:
            download_urls["1080p"] = storage.get_signed_url(
                job.output_1080p_storage_key,
                filename=f"{base_name}-1080p.mp4",
                download=True,
            )

    return ConversionJobResponse(
        id=job.id,
        video_id=job.video_id,
        style_id=job.style_id,
        style_name=style.name if style else job.style_id,
        prompt=job.prompt,
        target_resolution=job.target_resolution,
        preserve_audio=job.preserve_audio,
        trim_start=job.trim_start,
        trim_end=job.trim_end,
        provider_used=job.provider_used,
        is_demo_mode=job.is_demo_mode,
        status=job.status,
        stage_index=job.stage_index,
        stage_label=job.stage_label,
        progress_percent=job.progress_percent,
        eta_seconds=job.eta_seconds,
        retry_count=job.retry_count,
        error_message=job.error_message,
        logs=job.logs or [],
        total_segments=job.total_segments,
        completed_segments=job.completed_segments,
        upscaled_with_ai=job.upscaled_with_ai,
        credits_charged=job.credits_charged,
        output_width=job.output_width,
        output_height=job.output_height,
        output_fps=job.output_fps,
        output_duration_seconds=job.output_duration_seconds,
        output_file_size_bytes=job.output_file_size_bytes,
        output_muted_size_bytes=job.output_muted_size_bytes,
        output_1080p_size_bytes=job.output_1080p_size_bytes,
        original_video_url=(
            storage.get_signed_url(video.storage_key)
            if video and not video.deleted_at
            else None
        ),
        anime_video_url=(
            storage.get_signed_url(job.output_storage_key)
            if job.output_storage_key and job.status == "completed"
            else None
        ),
        preview_original_url=(
            storage.get_signed_url(job.preview_original_key)
            if job.preview_original_key
            else None
        ),
        preview_anime_url=(
            storage.get_signed_url(job.preview_anime_key)
            if job.preview_anime_key
            else None
        ),
        download_urls=download_urls,
        expires_at=job.expires_at,
        started_at=job.started_at,
        completed_at=job.completed_at,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


def _run_inline_job(job_id: str) -> None:
    db = SessionLocal()
    try:
        run_conversion_pipeline(db, job_id)
    finally:
        db.close()


def _enqueue_job(job: ConversionJob, background_tasks: BackgroundTasks, db: Session) -> None:
    settings = get_settings()
    if settings.run_jobs_inline:
        background_tasks.add_task(_run_inline_job, job.id)
        return
    try:
        async_result = process_conversion_job.delay(job.id)
        job.celery_task_id = async_result.id
        db.commit()
    except Exception:
        if settings.environment == "development":
            background_tasks.add_task(_run_inline_job, job.id)
        else:
            raise


@router.post("", response_model=ConversionJobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: CreateJobRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    reset_monthly_usage_if_due(db, current_user)
    limits = get_plan_limits(current_user.plan)

    style = get_style(payload.style_id)
    if not style:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Selected anime style does not exist.",
        )

    res_spec = RESOLUTION_MAP.get(payload.target_resolution)
    if not res_spec:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported output resolution.",
        )
    if res_spec["premium"] and current_user.plan != "premium":
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"{payload.target_resolution} export requires a Premium plan.",
        )

    video = db.get(VideoAsset, payload.video_id)
    if not video or video.user_id != current_user.id or video.deleted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Source video not found or has expired.",
        )

    trim_start = max(0.0, payload.trim_start)
    trim_end = payload.trim_end if payload.trim_end is not None else video.duration_seconds
    if trim_end > video.duration_seconds:
        trim_end = video.duration_seconds
    if trim_end <= trim_start or (trim_end - trim_start) < 0.5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Trim range must be at least 0.5 seconds.",
        )

    effective_duration = trim_end - trim_start
    if effective_duration > limits["max_duration_seconds"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Clip length ({effective_duration:.1f}s) exceeds your {limits['name']} plan limit "
                f"of {limits['max_duration_seconds']}s. Please trim the video or upgrade."
            ),
        )

    if current_user.monthly_jobs_used >= limits["monthly_jobs"]:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Monthly limit of {limits['monthly_jobs']} conversions reached.",
        )

    credits_needed = calculate_credits_required(effective_duration, payload.target_resolution)
    if current_user.credits_balance < credits_needed:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=(
                f"Insufficient credits: this conversion needs {credits_needed} credits, "
                f"and you have {current_user.credits_balance}."
            ),
        )

    provider = settings.resolved_ai_provider
    job = ConversionJob(
        user_id=current_user.id,
        video_id=video.id,
        style_id=style.id,
        prompt=payload.prompt.strip() or style.default_prompt,
        target_resolution=payload.target_resolution,
        preserve_audio=payload.preserve_audio,
        trim_start=round(trim_start, 3),
        trim_end=round(trim_end, 3),
        seed=random.randint(1000, 999999),
        provider_used=provider,
        is_demo_mode=(provider == "demo"),
        status="queued",
        stage_index=1,
        stage_label="Uploading video",
        progress_percent=2,
        credits_charged=credits_needed,
        logs=[],
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    debit_credits(
        db,
        current_user,
        credits_needed,
        job.id,
        f"{style.name} ({payload.target_resolution}, {effective_duration:.1f}s)",
    )
    _enqueue_job(job, background_tasks, db)
    return serialize_job(job, db)


@router.get("", response_model=list[ConversionJobResponse])
def list_jobs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(ConversionJob)
        .where(ConversionJob.user_id == current_user.id)
        .order_by(ConversionJob.created_at.desc())
        .limit(50)
    ).all()
    return [serialize_job(j, db) for j in rows]


@router.get("/{job_id}", response_model=ConversionJobResponse)
def get_job(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.get(ConversionJob, job_id)
    if not job or job.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    return serialize_job(job, db)


@router.get("/{job_id}/events")
async def stream_job_events(
    job_id: str,
    token: str | None = Query(default=None),
    cookie_token: str | None = Cookie(default=None, alias=AUTH_COOKIE_NAME),
):
    """Server-Sent Events stream so the processing dashboard updates live and survives refresh."""
    effective_token = token or cookie_token
    if not effective_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token required.")
    user_id = decode_access_token(effective_token)

    async def event_generator():
        last_key = ""
        for _ in range(1800):
            db = SessionLocal()
            try:
                job = db.get(ConversionJob, job_id)
                if not job or job.user_id != user_id:
                    yield f"event: error\ndata: {json.dumps({'detail': 'Job not found'})}\n\n"
                    return
                payload = serialize_job(job, db).model_dump(mode="json")
                state_key = f"{job.status}:{job.stage_index}:{job.progress_percent}:{len(job.logs or [])}"
                if state_key != last_key:
                    yield f"event: update\ndata: {json.dumps(payload)}\n\n"
                    last_key = state_key
                if job.status in ("completed", "failed", "expired"):
                    return
            finally:
                db.close()
            await asyncio.sleep(1.5)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


@router.post("/{job_id}/retry", response_model=ConversionJobResponse)
def retry_job(
    job_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.get(ConversionJob, job_id)
    if not job or job.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    if job.status != "failed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only failed jobs can be retried.",
        )

    duration = (job.trim_end or 10.0) - job.trim_start
    credits_needed = calculate_credits_required(duration, job.target_resolution)
    if current_user.credits_balance < credits_needed:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Insufficient credits to retry this conversion.",
        )

    job.status = "queued"
    job.stage_index = 1
    job.stage_label = "Uploading video"
    job.progress_percent = 2
    job.error_message = None
    job.retry_count += 1
    job.credits_charged = credits_needed
    db.commit()

    debit_credits(
        db,
        current_user,
        credits_needed,
        job.id,
        f"Retry #{job.retry_count} ({job.target_resolution})",
    )
    _enqueue_job(job, background_tasks, db)
    return serialize_job(job, db)


@router.delete("/{job_id}")
def delete_job(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.get(ConversionJob, job_id)
    if not job or job.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    storage = get_storage()
    for key in (
        job.output_storage_key,
        job.output_muted_storage_key,
        job.output_1080p_storage_key,
        job.preview_original_key,
        job.preview_anime_key,
    ):
        if key:
            storage.delete(key)

    db.delete(job)
    db.commit()
    return {"ok": True}
