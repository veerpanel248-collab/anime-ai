from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session
import stripe

from app.config import get_settings
from app.database import get_db
from app.models import CreditTransaction, User
from app.schemas import CheckoutSessionRequest, CheckoutSessionResponse
from app.security import get_current_user
from app.services.billing import create_stripe_checkout_url, get_plan_limits

router = APIRouter(prefix="/billing", tags=["Billing & Subscriptions"])


@router.get("/plans")
def list_plans():
    return {
        "free": get_plan_limits("free"),
        "premium": get_plan_limits("premium"),
    }


@router.post("/checkout", response_model=CheckoutSessionResponse)
def start_checkout(
    payload: CheckoutSessionRequest,
    current_user: User = Depends(get_current_user),
):
    if current_user.plan == "premium":
        return CheckoutSessionResponse(
            checkout_url=None,
            mode="not_configured",
            message="Your account is already on the Premium plan.",
        )
    url, message = create_stripe_checkout_url(current_user)
    return CheckoutSessionResponse(
        checkout_url=url,
        mode="stripe" if url else "not_configured",
        message=message,
    )


@router.post("/webhook")
async def stripe_webhook(
    request: Request,
    stripe_signature: str | None = Header(default=None, alias="Stripe-Signature"),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    if not settings.stripe_webhook_secret or not settings.stripe_secret_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Stripe webhook is not configured.",
        )
    if not stripe_signature:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing signature.")

    payload = await request.body()
    stripe.api_key = settings.stripe_secret_key
    try:
        event = stripe.Webhook.construct_event(
            payload=payload,
            sig_header=stripe_signature,
            secret=settings.stripe_webhook_secret,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Webhook verification failed: {exc}",
        ) from exc

    if event["type"] == "checkout.session.completed":
        session_obj = event["data"]["object"]
        user_id = session_obj.get("metadata", {}).get("user_id")
        if user_id:
            user = db.get(User, user_id)
            if user:
                user.plan = "premium"
                user.stripe_customer_id = session_obj.get("customer")
                user.stripe_subscription_id = session_obj.get("subscription")
                user.credits_balance += settings.premium_monthly_credits
                db.add(
                    CreditTransaction(
                        user_id=user.id,
                        delta=settings.premium_monthly_credits,
                        reason="Upgraded to Premium plan",
                    )
                )
                db.commit()

    return {"received": True}
