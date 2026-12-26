from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import User, VideoAsset
from app.schemas import VideoAssetResponse
from app.security import get_current_user
from app.services.ffmpeg_service import FFmpegError, probe_video
from app.storage import get_storage, verify_storage_signature

router = APIRouter(tags=["Videos & Storage"])

ALLOWED_EXTENSIONS = {".mp4", ".mov", ".webm"}
ALLOWED_MIME_PREFIXES = ("video/mp4", "video/quicktime", "video/webm", "application/octet-stream")


def _serialize_video(video: VideoAsset) -> VideoAssetResponse:
    storage = get_storage()
    return VideoAssetResponse(
        id=video.id,
        original_filename=video.original_filename,
        content_type=video.content_type,
        file_size_bytes=video.file_size_bytes,
        duration_seconds=video.duration_seconds,
        width=video.width,
        height=video.height,
        fps=video.fps,
        has_audio=video.has_audio,
        codec=video.codec,
        preview_url=storage.get_signed_url(video.storage_key) if not video.deleted_at else None,
        expires_at=video.expires_at,
        created_at=video.created_at,
    )


@router.post("/videos/upload", response_model=VideoAssetResponse, status_code=status.HTTP_201_CREATED)
async def upload_video(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    storage = get_storage()

    orig_name = Path(file.filename or "upload.mp4").name
    ext = Path(orig_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported video format. Please upload an MP4, MOV, or WebM file.",
        )

    content_type = file.content_type or "video/mp4"
    if not any(content_type.startswith(prefix) for prefix in ALLOWED_MIME_PREFIXES):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported MIME type: {content_type}.",
        )

    max_bytes = settings.max_upload_mb * 1024 * 1024
    total_bytes = 0
    tmp_path: Path | None = None

    try:
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
            tmp_path = Path(tmp.name)
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > max_bytes:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"File exceeds the {settings.max_upload_mb} MB upload limit.",
                    )
                tmp.write(chunk)

        if total_bytes == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded video file is empty.",
            )

        try:
            meta = probe_video(tmp_path)
        except FFmpegError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Could not read video file: {exc}",
            ) from exc

        video_id = uuid4().hex
        storage_key = f"uploads/{current_user.id}/{video_id}{ext}"
        stored_mime = (
            "video/quicktime"
            if ext == ".mov"
            else ("video/webm" if ext == ".webm" else "video/mp4")
        )
        storage.save_file(storage_key, tmp_path, content_type=stored_mime)

        retention_hours = (
            settings.retention_hours_premium
            if current_user.plan == "premium"
            else settings.retention_hours_free
        )
        asset = VideoAsset(
            id=video_id,
            user_id=current_user.id,
            original_filename=orig_name[:255],
            content_type=stored_mime,
            storage_key=storage_key,
            file_size_bytes=total_bytes,
            duration_seconds=meta.duration_seconds,
            width=meta.width,
            height=meta.height,
            fps=meta.fps,
            has_audio=meta.has_audio,
            codec=meta.codec,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=retention_hours),
        )
        db.add(asset)
        db.commit()
        db.refresh(asset)
        return _serialize_video(asset)
    finally:
        if tmp_path and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


@router.get("/videos", response_model=list[VideoAssetResponse])
def list_user_videos(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(VideoAsset)
        .where(VideoAsset.user_id == current_user.id, VideoAsset.deleted_at.is_(None))
        .order_by(VideoAsset.created_at.desc())
        .limit(50)
    ).all()
    return [_serialize_video(v) for v in rows]


@router.get("/videos/{video_id}", response_model=VideoAssetResponse)
def get_video(
    video_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    video = db.get(VideoAsset, video_id)
    if not video or video.user_id != current_user.id or video.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found.")
    return _serialize_video(video)


@router.get("/storage/local/{storage_key:path}")
def serve_local_storage(
    storage_key: str,
    expires: int = Query(...),
    sig: str = Query(...),
    download: int = Query(0),
    filename: str | None = Query(None),
):
    settings = get_settings()
    if settings.storage_backend != "local":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not available.")
    if not verify_storage_signature(
        storage_key,
        expires,
        bool(download),
        sig,
        settings.jwt_secret_key,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Signed link is invalid or expired.",
        )

    storage = get_storage()
    try:
        file_path = storage.get_local_path(storage_key)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid key.") from exc

    if not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File no longer exists.")

    media_type = "application/octet-stream"
    if file_path.suffix == ".mp4":
        media_type = "video/mp4"
    elif file_path.suffix == ".mov":
        media_type = "video/quicktime"
    elif file_path.suffix == ".webm":
        media_type = "video/webm"
    elif file_path.suffix in (".jpg", ".jpeg"):
        media_type = "image/jpeg"

    headers = {}
    if download:
        safe_name = Path(filename or file_path.name).name.replace('"', "")
        headers["Content-Disposition"] = f'attachment; filename="{safe_name}"'

    return FileResponse(path=file_path, media_type=media_type, headers=headers)
