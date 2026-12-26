from datetime import datetime, timedelta, timezone
import math
from pathlib import Path
import shutil

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import ConversionJob, User, VideoAsset
from app.services.ai_providers import AIProviderClient
from app.services.billing import refund_credits
from app.services.ffmpeg_service import (
    apply_demo_style_filter,
    concat_segments,
    extract_audio,
    extract_preview_frame,
    mux_audio,
    probe_video,
    scale_with_aspect_preservation,
    split_into_segments,
    trim_video,
    upscale_fallback_demo_preserve_aspect,
)
from app.storage import get_storage
from app.styles import PROCESSING_STAGES, RESOLUTION_MAP, get_style


def _stage_label(stage_index: int) -> str:
    for stage in PROCESSING_STAGES:
        if stage["index"] == stage_index:
            return stage["label"]
    return "Processing"


def _append_log(job: ConversionJob, stage_index: int, message: str) -> None:
    logs = list(job.logs or [])
    logs.append(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "stage": stage_index,
            "message": message,
        }
    )
    job.logs = logs[-80:]


def _set_stage(
    db: Session,
    job: ConversionJob,
    stage_index: int,
    progress: int,
    message: str,
    eta_seconds: int | None = None,
) -> None:
    job.stage_index = stage_index
    job.stage_label = _stage_label(stage_index)
    job.progress_percent = max(0, min(100, progress))
    job.eta_seconds = eta_seconds
    _append_log(job, stage_index, message)
    db.commit()


def run_conversion_pipeline(db: Session, job_id: str) -> None:
    """
    Executes the 9-stage Anime AI conversion pipeline end-to-end.
    Preserves original duration, frame rate, audio sync, and character seed across segments.
    Runs AI upscaling via Real-ESRGAN whenever source resolution < target resolution (non-demo).
    """
    settings = get_settings()
    storage = get_storage()

    job = db.get(ConversionJob, job_id)
    if not job:
        return

    video = db.get(VideoAsset, job.video_id)
    user = db.get(User, job.user_id)
    style = get_style(job.style_id)
    if not video or not user or not style:
        job.status = "failed"
        job.error_message = "Associated video, user, or anime style was not found."
        db.commit()
        return

    provider = settings.resolved_ai_provider
    is_demo = provider == "demo"
    if is_demo and not settings.allow_demo_mode:
        job.status = "failed"
        job.error_message = "No AI video-to-video provider configured and demo mode is disabled."
        refund_credits(db, user, job.credits_charged, job.id, "Refund: AI provider unavailable")
        db.commit()
        return

    job.provider_used = provider
    job.is_demo_mode = is_demo
    job.status = "processing"
    job.error_message = None
    job.started_at = datetime.now(timezone.utc)
    db.commit()

    work_dir = Path(settings.local_storage_root) / "work" / job.id
    if work_dir.exists():
        shutil.rmtree(work_dir, ignore_errors=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    temp_s3_keys: list[str] = []

    try:
        _set_stage(
            db, job, 1, 6,
            f"Source verified ({video.width}x{video.height}, {video.fps:.2f} fps, {video.duration_seconds:.1f}s).",
            eta_seconds=90 if is_demo else 240,
        )
        raw_input = work_dir / "source_input.mp4"
        storage.download_to_path(video.storage_key, raw_input)

        _set_stage(db, job, 2, 16, "Trimming video and preparing segment frames.", eta_seconds=75 if is_demo else 210)
        trimmed = work_dir / "trimmed.mp4"
        trim_end = job.trim_end if job.trim_end and job.trim_end <= video.duration_seconds else None
        trim_video(raw_input, trimmed, job.trim_start, trim_end)
        meta = probe_video(trimmed)

        orig_preview = work_dir / "preview_original.jpg"
        extract_preview_frame(trimmed, orig_preview, at_seconds=min(0.8, meta.duration_seconds / 2))
        orig_preview_key = f"previews/{job.id}/original.jpg"
        storage.save_file(orig_preview_key, orig_preview, content_type="image/jpeg")
        job.preview_original_key = orig_preview_key

        audio_path = extract_audio(trimmed, work_dir / "original_audio.m4a") if job.preserve_audio else None

        segment_dir = work_dir / "segments"
        segments = split_into_segments(trimmed, segment_dir, segment_seconds=settings.segment_duration_seconds)
        job.total_segments = max(1, len(segments))
        job.completed_segments = 0
        _set_stage(
            db, job, 3, 24,
            f"Analyzed {meta.duration_seconds:.1f}s clip into {len(segments)} temporal segment(s); audio={'present' if audio_path else 'muted/none'}.",
            eta_seconds=max(20, len(segments) * (12 if is_demo else 55)),
        )

        processed_segments: list[Path] = []
        ai_client = AIProviderClient(settings)
        mode_note = (
            "DEMO MODE active (no AI API key configured): applying FFmpeg preview filter, NOT real AI conversion."
            if is_demo
            else f"Running {provider.upper()} video-to-video engine with seed {job.seed} for character consistency."
        )
        _set_stage(db, job, 4, 30, mode_note, eta_seconds=max(15, len(segments) * (10 if is_demo else 50)))

        for idx, seg_path in enumerate(segments, start=1):
            out_seg = work_dir / f"anime_seg_{idx:04d}.mp4"
            if is_demo:
                apply_demo_style_filter(seg_path, out_seg, style=style, fps=meta.fps)
            else:
                seg_url: str | None = None
                if settings.storage_backend == "s3":
                    seg_key = f"work/{job.id}/seg_{idx:04d}.mp4"
                    storage.save_file(seg_key, seg_path, content_type="video/mp4")
                    temp_s3_keys.append(seg_key)
                    seg_url = storage.get_signed_url(seg_key)

                ai_client.stylize_segment(
                    provider=provider,
                    segment_url=seg_url,
                    segment_path=seg_path,
                    style=style,
                    prompt=job.prompt,
                    seed=job.seed,
                    target_fps=meta.fps,
                    output_path=out_seg,
                )

            processed_segments.append(out_seg)
            job.completed_segments = idx
            seg_pct = 30 + int((idx / max(1, len(segments))) * 30)
            remaining = max(10, (len(segments) - idx) * (8 if is_demo else 45))
            _set_stage(
                db, job, 4, seg_pct,
                f"Stylized segment {idx}/{len(segments)} ({style.name}).",
                eta_seconds=remaining,
            )

        _set_stage(db, job, 5, 66, "Stitching segments with temporal deflicker and locked frame rate.", eta_seconds=25)
        stitched = work_dir / "stitched.mp4"
        concat_segments(processed_segments, stitched, target_fps=meta.fps)

        _set_stage(
            db, job, 6, 74,
            "Preserving original audio synchronization and generating audio-free variant."
            if audio_path
            else "No audio requested or present; preparing clean silent MP4.",
            eta_seconds=20,
        )

        res_spec = RESOLUTION_MAP.get(job.target_resolution, RESOLUTION_MAP["1080p"])
        target_w, target_h = res_spec["width"], res_spec["height"]
        stitched_meta = probe_video(stitched)
        needs_upscale = stitched_meta.height < target_h and stitched_meta.width < target_w

        scaled_video = work_dir / "scaled_video.mp4"
        if needs_upscale:
            scale_factor = min(4.0, max(target_w / stitched_meta.width, target_h / stitched_meta.height))
            if is_demo:
                _set_stage(
                    db, job, 7, 82,
                    f"DEMO MODE: aspect-preserving Lanczos resize to {job.target_resolution} (Real-ESRGAN runs when AI API key is set).",
                    eta_seconds=15,
                )
                upscale_fallback_demo_preserve_aspect(stitched, scaled_video, target_w, target_h, meta.fps)
                job.upscaled_with_ai = False
            else:
                _set_stage(
                    db, job, 7, 82,
                    f"Running Real-ESRGAN AI upscaling ({math.ceil(scale_factor)}x) to {job.target_resolution}.",
                    eta_seconds=60,
                )
                stitched_url: str | None = None
                if settings.storage_backend == "s3":
                    st_key = f"work/{job.id}/stitched.mp4"
                    storage.save_file(st_key, stitched, content_type="video/mp4")
                    temp_s3_keys.append(st_key)
                    stitched_url = storage.get_signed_url(st_key)

                upscaled_raw = work_dir / "ai_upscaled.mp4"
                ai_client.upscale_video(
                    provider=provider,
                    video_url=stitched_url,
                    video_path=stitched,
                    scale_factor=scale_factor,
                    target_label=job.target_resolution,
                    output_path=upscaled_raw,
                )
                scale_with_aspect_preservation(upscaled_raw, scaled_video, target_w, target_h, meta.fps)
                job.upscaled_with_ai = True
        else:
            _set_stage(db, job, 7, 82, f"Normalizing output cleanly to {job.target_resolution} without stretching.", eta_seconds=12)
            scale_with_aspect_preservation(stitched, scaled_video, target_w, target_h, meta.fps)
            job.upscaled_with_ai = False

        _set_stage(db, job, 8, 92, "Encoding final H.264/AAC MP4 outputs and preview frame.", eta_seconds=8)
        final_main = work_dir / "final_main.mp4"
        mux_audio(scaled_video, audio_path, final_main)
        final_meta = probe_video(final_main)

        final_muted = work_dir / "final_muted.mp4"
        mux_audio(scaled_video, None, final_muted)

        main_key = f"outputs/{job.id}/anime_{job.target_resolution}.mp4"
        muted_key = f"outputs/{job.id}/anime_{job.target_resolution}_no_audio.mp4"
        main_size = storage.save_file(main_key, final_main, content_type="video/mp4")
        muted_size = storage.save_file(muted_key, final_muted, content_type="video/mp4")

        alt_1080p_key: str | None = None
        alt_1080p_size: int | None = None
        if job.target_resolution in ("1440p", "2160p"):
            v_1080 = work_dir / "scaled_1080p.mp4"
            scale_with_aspect_preservation(scaled_video, v_1080, 1920, 1080, meta.fps)
            final_1080 = work_dir / "final_1080p.mp4"
            mux_audio(v_1080, audio_path, final_1080)
            alt_1080p_key = f"outputs/{job.id}/anime_1080p.mp4"
            alt_1080p_size = storage.save_file(alt_1080p_key, final_1080, content_type="video/mp4")

        anime_preview = work_dir / "preview_anime.jpg"
        extract_preview_frame(final_main, anime_preview, at_seconds=min(0.8, final_meta.duration_seconds / 2))
        anime_preview_key = f"previews/{job.id}/anime.jpg"
        storage.save_file(anime_preview_key, anime_preview, content_type="image/jpeg")

        retention_hours = (
            settings.retention_hours_premium if user.plan == "premium" else settings.retention_hours_free
        )
        job.output_storage_key = main_key
        job.output_muted_storage_key = muted_key
        job.output_1080p_storage_key = alt_1080p_key
        job.preview_anime_key = anime_preview_key
        job.output_width = final_meta.width
        job.output_height = final_meta.height
        job.output_fps = final_meta.fps
        job.output_duration_seconds = final_meta.duration_seconds
        job.output_file_size_bytes = main_size
        job.output_muted_size_bytes = muted_size
        job.output_1080p_size_bytes = alt_1080p_size
        job.expires_at = datetime.now(timezone.utc) + timedelta(hours=retention_hours)
        job.completed_at = datetime.now(timezone.utc)
        job.status = "completed"
        _set_stage(
            db, job, 9, 100,
            "Demo preview ready to download." if is_demo else "Anime video conversion complete and ready to download.",
            eta_seconds=0,
        )
    except Exception as exc:
        db.rollback()
        failed_job = db.get(ConversionJob, job_id)
        if failed_job:
            failed_job.status = "failed"
            failed_job.error_message = str(exc)[:1000]
            failed_job.eta_seconds = None
            _append_log(failed_job, failed_job.stage_index, f"Error: {failed_job.error_message}")
            owner = db.get(User, failed_job.user_id)
            if owner and failed_job.credits_charged > 0:
                refund_credits(
                    db,
                    owner,
                    failed_job.credits_charged,
                    failed_job.id,
                    f"Automatic refund for failed job {failed_job.id[:8]}",
                )
                failed_job.credits_charged = 0
            db.commit()
        raise
    finally:
        for key in temp_s3_keys:
            storage.delete(key)
        shutil.rmtree(work_dir, ignore_errors=True)
