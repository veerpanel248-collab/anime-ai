from fastapi import APIRouter

from app.config import get_settings
from app.schemas import AnimeStyleResponse, AppCapabilitiesResponse
from app.services.billing import get_plan_limits
from app.styles import PROCESSING_STAGES, RESOLUTION_MAP, list_styles

router = APIRouter(tags=["Styles & Capabilities"])


@router.get("/styles", response_model=list[AnimeStyleResponse])
def get_anime_styles():
    return [
        AnimeStyleResponse(
            id=s.id,
            name=s.name,
            tagline=s.tagline,
            description=s.description,
            default_prompt=s.default_prompt,
            accent_from=s.accent_from,
            accent_to=s.accent_to,
            tags=s.tags,
            recommended_for=s.recommended_for,
        )
        for s in list_styles()
    ]


@router.get("/capabilities", response_model=AppCapabilitiesResponse)
def get_capabilities():
    settings = get_settings()
    provider = settings.resolved_ai_provider
    is_demo = provider == "demo"
    resolutions = [
        {"id": key, **meta}
        for key, meta in RESOLUTION_MAP.items()
    ]
    return AppCapabilitiesResponse(
        ai_provider=provider,
        is_demo_mode=is_demo,
        demo_banner=(
            "DEMO MODE: No AI API key (FAL_KEY or REPLICATE_API_TOKEN) is configured on the backend. "
            "Conversions run FFmpeg preview stylization filters only and are clearly watermarked — "
            "never presented as real AI video-to-video output."
            if is_demo
            else None
        ),
        max_upload_mb=settings.max_upload_mb,
        supported_formats=["MP4", "MOV", "WebM"],
        supported_resolutions=resolutions,
        processing_stages=PROCESSING_STAGES,
        plans={
            "free": get_plan_limits("free"),
            "premium": get_plan_limits("premium"),
        },
    )
