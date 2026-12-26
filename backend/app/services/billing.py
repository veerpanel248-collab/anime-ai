from datetime import datetime, timezone
import math

from sqlalchemy.orm import Session
import stripe

from app.config import get_settings
from app.models import CreditTransaction, User
from app.styles import RESOLUTION_MAP


def get_plan_limits(plan: str) -> dict:
    settings = get_settings()
    if plan == "premium":
        return {
            "name": "Premium",
            "price_usd_monthly": 29,
            "max_duration_seconds": settings.premium_max_duration_seconds,
            "monthly_jobs": settings.premium_monthly_jobs,
            "monthly_credits": settings.premium_monthly_credits,
            "allows_4k": True,
            "allows_1440p": True,
            "retention_hours": settings.retention_hours_premium,
            "features": [
                "Up to 2160p 4K AI upscaling",
                "Videos up to 5 minutes long",
                "120 conversions / month",
                "2,000 monthly credits",
                "Priority GPU queue",
                "7-day secure cloud retention",
            ],
        }
    return {
        "name": "Free",
        "price_usd_monthly": 0,
        "max_duration_seconds": settings.free_max_duration_seconds,
        "monthly_jobs": settings.free_monthly_jobs,
        "monthly_credits": settings.free_starting_credits,
        "allows_4k": False,
        "allows_1440p": False,
        "retention_hours": settings.retention_hours_free,
        "features": [
            "720p & 1080p Full HD exports",
            "Videos up to 30 seconds",
            "5 conversions / month",
            "100 starter credits",
            "Original audio preserved",
            "24-hour file retention",
        ],
    }


def calculate_credits_required(duration_seconds: float, target_resolution: str) -> int:
    spec = RESOLUTION_MAP.get(target_resolution, RESOLUTION_MAP["1080p"])
    base = max(5, math.ceil(duration_seconds) * 2)
    return int(math.ceil(base * float(spec["credit_multiplier"])))


def reset_monthly_usage_if_due(db: Session, user: User) -> None:
    now = datetime.now(timezone.utc)
    if user.usage_period_start.tzinfo is None:
        start = user.usage_period_start.replace(tzinfo=timezone.utc)
    else:
        start = user.usage_period_start
    if (now - start).days >= 30:
        user.monthly_jobs_used = 0
        user.usage_period_start = now
        if user.plan == "premium":
            settings = get_settings()
            grant = settings.premium_monthly_credits
            user.credits_balance += grant
            db.add(
                CreditTransaction(
                    user_id=user.id,
                    delta=grant,
                    reason="Monthly Premium credit refill",
                )
            )
        db.commit()


def debit_credits(db: Session, user: User, amount: int, job_id: str, reason: str) -> None:
    user.credits_balance -= amount
    user.monthly_jobs_used += 1
    db.add(CreditTransaction(user_id=user.id, job_id=job_id, delta=-amount, reason=reason))
    db.commit()


def refund_credits(db: Session, user: User, amount: int, job_id: str, reason: str) -> None:
    if amount <= 0:
        return
    user.credits_balance += amount
    user.monthly_jobs_used = max(0, user.monthly_jobs_used - 1)
    db.add(CreditTransaction(user_id=user.id, job_id=job_id, delta=amount, reason=reason))
    db.commit()


def create_stripe_checkout_url(user: User) -> tuple[str | None, str]:
    settings = get_settings()
    if not settings.stripe_secret_key or not settings.stripe_premium_price_id:
        return None, (
            "Stripe billing is not yet configured in environment variables "
            "(STRIPE_SECRET_KEY / STRIPE_PREMIUM_PRICE_ID)."
        )
    stripe.api_key = settings.stripe_secret_key
    session = stripe.checkout.Session.create(
        mode="subscription",
        customer_email=user.email,
        line_items=[{"price": settings.stripe_premium_price_id, "quantity": 1}],
        metadata={"user_id": user.id, "target_plan": "premium"},
        success_url=f"{settings.frontend_url}/dashboard?billing=success",
        cancel_url=f"{settings.frontend_url}/dashboard?billing=cancelled",
    )
    return session.url, "Checkout session created."
