from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import ConversionJob, CreditTransaction, User
from app.routers.jobs import serialize_job
from app.schemas import CreditEntryResponse, DashboardSummaryResponse, UserResponse
from app.security import get_current_user
from app.services.billing import get_plan_limits, reset_monthly_usage_if_due

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    reset_monthly_usage_if_due(db, current_user)

    jobs = db.scalars(
        select(ConversionJob)
        .where(ConversionJob.user_id == current_user.id)
        .order_by(ConversionJob.created_at.desc())
        .limit(25)
    ).all()

    txns = db.scalars(
        select(CreditTransaction)
        .where(CreditTransaction.user_id == current_user.id)
        .order_by(CreditTransaction.created_at.desc())
        .limit(20)
    ).all()

    provider = settings.resolved_ai_provider
    return DashboardSummaryResponse(
        user=UserResponse.model_validate(current_user),
        plan_limits=get_plan_limits(current_user.plan),
        is_demo_mode=(provider == "demo"),
        ai_provider=provider,
        total_jobs=len(jobs),
        completed_jobs=sum(1 for j in jobs if j.status == "completed"),
        active_jobs=sum(1 for j in jobs if j.status in ("queued", "processing")),
        failed_jobs=sum(1 for j in jobs if j.status == "failed"),
        recent_jobs=[serialize_job(j, db) for j in jobs],
        recent_transactions=[CreditEntryResponse.model_validate(t) for t in txns],
    )
