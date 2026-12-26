from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

ResolutionOption = Literal["720p", "1080p", "1440p", "2160p"]


# ── Auth ────────────────────────────────────────────────────────────────────────
class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: EmailStr
    full_name: str
    plan: str
    credits_balance: int
    monthly_jobs_used: int
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ── Styles ──────────────────────────────────────────────────────────────────────
class AnimeStyleResponse(BaseModel):
    id: str
    name: str
    tagline: str
    description: str
    default_prompt: str
    accent_from: str
    accent_to: str
    tags: list[str]
    recommended_for: str


class AppCapabilitiesResponse(BaseModel):
    ai_provider: str
    is_demo_mode: bool
    demo_banner: str | None
    max_upload_mb: int
    supported_formats: list[str]
    supported_resolutions: list[dict]
    processing_stages: list[dict]
    plans: dict


# ── Videos ──────────────────────────────────────────────────────────────────────
class VideoAssetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    original_filename: str
    content_type: str
    file_size_bytes: int
    duration_seconds: float
    width: int
    height: int
    fps: float
    has_audio: bool
    codec: str
    preview_url: str | None = None
    expires_at: datetime | None = None
    created_at: datetime


# ── Jobs ────────────────────────────────────────────────────────────────────────
class CreateJobRequest(BaseModel):
    video_id: str
    style_id: str
    prompt: str = Field(default="", max_length=600)
    target_resolution: ResolutionOption = "1080p"
    preserve_audio: bool = True
    trim_start: float = Field(default=0.0, ge=0.0)
    trim_end: float | None = Field(default=None, gt=0.0)


class JobLogEntry(BaseModel):
    timestamp: str
    stage: int
    message: str


class ConversionJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    video_id: str
    style_id: str
    style_name: str = ""
    prompt: str
    target_resolution: str
    preserve_audio: bool
    trim_start: float
    trim_end: float | None
    provider_used: str
    is_demo_mode: bool
    status: str
    stage_index: int
    stage_label: str
    progress_percent: int
    eta_seconds: int | None
    retry_count: int
    error_message: str | None
    logs: list[dict]
    total_segments: int
    completed_segments: int
    upscaled_with_ai: bool
    credits_charged: int
    output_width: int | None
    output_height: int | None
    output_fps: float | None
    output_duration_seconds: float | None
    output_file_size_bytes: int | None
    output_muted_size_bytes: int | None
    output_1080p_size_bytes: int | None
    original_video_url: str | None = None
    anime_video_url: str | None = None
    preview_original_url: str | None = None
    preview_anime_url: str | None = None
    download_urls: dict[str, str] = Field(default_factory=dict)
    expires_at: datetime | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


# ── Dashboard & Billing ─────────────────────────────────────────────────────────
class CreditEntryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    job_id: str | None
    delta: int
    reason: str
    created_at: datetime


class DashboardSummaryResponse(BaseModel):
    user: UserResponse
    plan_limits: dict
    is_demo_mode: bool
    ai_provider: str
    total_jobs: int
    completed_jobs: int
    active_jobs: int
    failed_jobs: int
    recent_jobs: list[ConversionJobResponse]
    recent_transactions: list[CreditEntryResponse]


class CheckoutSessionRequest(BaseModel):
    plan: Literal["premium"] = "premium"


class CheckoutSessionResponse(BaseModel):
    checkout_url: str | None
    mode: Literal["stripe", "not_configured"]
    message: str
