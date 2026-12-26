from datetime import datetime, timedelta, timezone

from app.models import User
from app.services.billing import (
    calculate_credits_required,
    debit_credits,
    refund_credits,
    reset_monthly_usage_if_due,
)


def test_credit_scaling_by_resolution_and_duration():
    c_720 = calculate_credits_required(10, "720p")
    c_1080 = calculate_credits_required(10, "1080p")
    c_1440 = calculate_credits_required(10, "1440p")
    c_4k = calculate_credits_required(10, "2160p")

    assert c_720 < c_1080 < c_1440 < c_4k
    assert calculate_credits_required(20, "1080p") > c_1080


def test_debit_and_refund_credits(db_session, registered_user):
    user = db_session.get(User, registered_user["user"]["id"])
    assert user is not None
    initial = user.credits_balance

    debit_credits(db_session, user, 30, "job_1", "Charge test")
    assert user.credits_balance == initial - 30
    assert user.monthly_jobs_used == 1

    refund_credits(db_session, user, 30, "job_1", "Refund test")
    assert user.credits_balance == initial
    assert user.monthly_jobs_used == 0


def test_monthly_usage_reset_refills_premium_credits(db_session, premium_user):
    premium_user.monthly_jobs_used = 45
    premium_user.usage_period_start = datetime.now(timezone.utc) - timedelta(days=31)
    start_credits = premium_user.credits_balance
    db_session.commit()

    reset_monthly_usage_if_due(db_session, premium_user)
    db_session.refresh(premium_user)
    assert premium_user.monthly_jobs_used == 0
    assert premium_user.credits_balance == start_credits + 2000


def test_billing_checkout_and_webhook_when_unconfigured(client, auth_headers):
    plans = client.get("/api/v1/billing/plans")
    assert plans.status_code == 200
    assert plans.json()["free"]["allows_4k"] is False
    assert plans.json()["premium"]["allows_4k"] is True

    checkout = client.post(
        "/api/v1/billing/checkout",
        json={"plan": "premium"},
        headers=auth_headers,
    )
    assert checkout.status_code == 200
    assert checkout.json()["mode"] == "not_configured"
    assert checkout.json()["checkout_url"] is None

    webhook = client.post("/api/v1/billing/webhook", content=b"{}")
    assert webhook.status_code == 503
