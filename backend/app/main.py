from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, engine
from app.routers import auth, billing, dashboard, jobs, styles, videos

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Creates tables cleanly for dev/quickstart; use Alembic migrations in production.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Anime AI — Video to Anime Converter API",
    version="1.0.0",
    description=(
        "Scalable video-to-anime transformation API with segmented V2V processing, "
        "original audio preservation, Real-ESRGAN 4K upscaling, Redis/Celery background jobs, "
        "and a clearly labeled Demo Mode when no AI API key is configured."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "environment": settings.environment,
        "ai_provider": settings.resolved_ai_provider,
        "is_demo_mode": settings.is_demo_mode,
        "storage_backend": settings.storage_backend,
    }


prefix = settings.api_prefix
app.include_router(auth.router, prefix=prefix)
app.include_router(styles.router, prefix=prefix)
app.include_router(videos.router, prefix=prefix)
app.include_router(jobs.router, prefix=prefix)
app.include_router(dashboard.router, prefix=prefix)
app.include_router(billing.router, prefix=prefix)
