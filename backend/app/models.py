from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_id() -> str:
    return uuid4().hex


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    plan: Mapped[str] = mapped_column(String(20), default="free", nullable=False)  # free | premium
    credits_balance: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    monthly_jobs_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    usage_period_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    stripe_customer_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    stripe_subscription_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    videos: Mapped[list["VideoAsset"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )
    jobs: Mapped[list["ConversionJob"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )
    credit_entries: Mapped[list["CreditTransaction"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )


class VideoAsset(Base):
    __tablename__ = "video_assets"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(80), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    duration_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)
    fps: Mapped[float] = mapped_column(Float, default=24.0, nullable=False)
    has_audio: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    codec: Mapped[str] = mapped_column(String(40), default="h264", nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    owner: Mapped["User"] = relationship(back_populates="videos")
    jobs: Mapped[list["ConversionJob"]] = relationship(back_populates="video")


class ConversionJob(Base):
    __tablename__ = "conversion_jobs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    video_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("video_assets.id", ondelete="CASCADE"), index=True, nullable=False
    )

    # Processing config
    style_id: Mapped[str] = mapped_column(String(60), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, default="", nullable=False)
    target_resolution: Mapped[str] = mapped_column(String(16), default="1080p", nullable=False)
    preserve_audio: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    trim_start: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    trim_end: Mapped[float | None] = mapped_column(Float, nullable=True)
    seed: Mapped[int] = mapped_column(Integer, default=42, nullable=False)

    # Execution & transparency
    provider_used: Mapped[str] = mapped_column(String(32), default="demo", nullable=False)
    is_demo_mode: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="queued", index=True, nullable=False)
    stage_index: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    stage_label: Mapped[str] = mapped_column(String(120), default="Uploading video", nullable=False)
    progress_percent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    eta_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    celery_task_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    logs: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)

    # Segment / quality tracking
    total_segments: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    completed_segments: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    upscaled_with_ai: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    credits_charged: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Outputs (main MP4 + optional muted MP4 + optional 1080p MP4 when 4K selected + preview frames)
    output_storage_key: Mapped[str | None] = mapped_column(String(512), nullable=True)
    output_muted_storage_key: Mapped[str | None] = mapped_column(String(512), nullable=True)
    output_1080p_storage_key: Mapped[str | None] = mapped_column(String(512), nullable=True)
    preview_original_key: Mapped[str | None] = mapped_column(String(512), nullable=True)
    preview_anime_key: Mapped[str | None] = mapped_column(String(512), nullable=True)
    output_width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_fps: Mapped[float | None] = mapped_column(Float, nullable=True)
    output_duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    output_file_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_muted_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_1080p_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)

    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    owner: Mapped["User"] = relationship(back_populates="jobs")
    video: Mapped["VideoAsset"] = relationship(back_populates="jobs")


class CreditTransaction(Base):
    __tablename__ = "credit_transactions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    job_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    delta: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(160), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    owner: Mapped["User"] = relationship(back_populates="credit_entries")
