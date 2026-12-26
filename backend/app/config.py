from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Core app
    app_name: str = "Anime AI"
    environment: Literal["development", "staging", "production"] = "development"
    api_prefix: str = "/api/v1"
    frontend_url: str = "http://localhost:3000"
    public_backend_url: str = "http://localhost:8000"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Security / Auth
    jwt_secret_key: str = "change-me-in-production-use-openssl-rand-hex-32"
    jwt_algorithm: str = "HS256"
    jwt_access_token_minutes: int = 60 * 24 * 7  # 7 days
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"

    # Database & Broker
    database_url: str = "postgresql+psycopg2://animeai:animeai@postgres:5432/animeai"
    redis_url: str = "redis://redis:6379/0"

    # Storage: "local" or "s3" (supports AWS S3, Cloudflare R2, MinIO)
    storage_backend: Literal["local", "s3"] = "local"
    local_storage_root: str = "/data/storage"
    s3_endpoint_url: str | None = None
    s3_region: str = "us-east-1"
    s3_bucket: str = "anime-ai-videos"
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None
    signed_url_expiry_seconds: int = 3600

    # Video limits & retention
    max_upload_mb: int = 500
    segment_duration_seconds: int = 6
    free_max_duration_seconds: int = 30
    premium_max_duration_seconds: int = 300
    free_monthly_jobs: int = 5
    premium_monthly_jobs: int = 120
    free_starting_credits: int = 100
    premium_monthly_credits: int = 2000
    retention_hours_free: int = 24
    retention_hours_premium: int = 168  # 7 days
    temp_file_retention_hours: int = 6

    # AI video-to-video providers (keep keys strictly on the backend!)
    ai_provider: Literal["auto", "fal", "replicate", "demo"] = "auto"
    fal_key: str | None = None
    fal_v2v_model: str = "fal-ai/animatediff-v2v"
    fal_upscaler_model: str = "fal-ai/video-upscaler"

    replicate_api_token: str | None = None
    replicate_v2v_version: str = Field(
        default="philz1337x/video-style-transfer",
        description="Replicate owner/model or owner/model:version hash",
    )
    replicate_upscaler_version: str = Field(
        default="lucataco/real-esrgan-video:3e56ce4b57863bd03048b42bc09bdd4db20d427cca5fde9d8ae4dc60e1bb4775",
        description="Replicate Real-ESRGAN video upscaler version",
    )

    # Demo mode safety flag: never fake AI conversion silently
    allow_demo_mode: bool = True

    # Billing (Stripe)
    stripe_secret_key: str | None = None
    stripe_webhook_secret: str | None = None
    stripe_premium_price_id: str | None = None

    # Celery / execution mode
    run_jobs_inline: bool = False

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def resolved_ai_provider(self) -> Literal["fal", "replicate", "demo"]:
        if self.ai_provider == "fal" and self.fal_key:
            return "fal"
        if self.ai_provider == "replicate" and self.replicate_api_token:
            return "replicate"
        if self.ai_provider == "demo":
            return "demo"
        if self.ai_provider == "auto":
            if self.fal_key:
                return "fal"
            if self.replicate_api_token:
                return "replicate"
        return "demo"

    @property
    def is_demo_mode(self) -> bool:
        return self.resolved_ai_provider == "demo"


@lru_cache
def get_settings() -> Settings:
    return Settings()
