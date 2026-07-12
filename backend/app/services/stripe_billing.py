from datetime import datetime, timedelta

import stripe
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.user import Subscription, SubscriptionPlan, SubscriptionStatus, User
from app.schemas.billing import BillingConfig, BillingPlan

settings = get_settings()

BILLABLE_PLANS: dict[SubscriptionPlan, dict[str, str | int]] = {
    SubscriptionPlan.school: {
        "label": "School Plan",
        "amount_cents": 999,
        "interval": "month",
    },
    SubscriptionPlan.premium: {
        "label": "Premium Plan",
        "amount_cents": 1999,
        "interval": "month",
    },
}


def stripe_enabled() -> bool:
    return bool(settings.stripe_secret_key)


def _configure_stripe() -> None:
    if not stripe_enabled():
        raise HTTPException(status_code=503, detail="Stripe payments are not configured")
    stripe.api_key = settings.stripe_secret_key


def get_billing_config() -> BillingConfig:
    plans = [
        BillingPlan(
            plan=plan,
            label=str(meta["label"]),
            amount_cents=int(meta["amount_cents"]),
            currency=settings.stripe_currency,
            interval=str(meta["interval"]),
        )
        for plan, meta in BILLABLE_PLANS.items()
    ]
    return BillingConfig(
        enabled=stripe_enabled(),
        publishable_key=settings.stripe_publishable_key,
        currency=settings.stripe_currency,
        plans=plans,
    )


def create_checkout_session(
    db: Session,
    *,
    user: User,
    plan: SubscriptionPlan,
    success_url: str | None,
    cancel_url: str | None,
) -> tuple[str, str]:
    if plan not in BILLABLE_PLANS:
        raise HTTPException(status_code=400, detail="Selected plan is not available for online payment")

    _configure_stripe()
    plan_meta = BILLABLE_PLANS[plan]
    resolved_success = success_url or settings.stripe_success_url
    resolved_cancel = cancel_url or settings.stripe_cancel_url
    if not resolved_success or not resolved_cancel:
        raise HTTPException(status_code=400, detail="Payment return URLs are required")

    session = stripe.checkout.Session.create(
        mode="subscription",
        customer_email=user.email,
        client_reference_id=user.id,
        success_url=resolved_success,
        cancel_url=resolved_cancel,
        metadata={
            "user_id": user.id,
            "plan": plan.value,
        },
        subscription_data={
            "metadata": {
                "user_id": user.id,
                "plan": plan.value,
            }
        },
        line_items=[
            {
                "price_data": {
                    "currency": settings.stripe_currency,
                    "unit_amount": int(plan_meta["amount_cents"]),
                    "recurring": {"interval": str(plan_meta["interval"])},
                    "product_data": {
                        "name": f"OESCanada Education Forest — {plan_meta['label']}",
                        "description": "Unlock premium forest levels, flying carpet, animal shield, and advanced challenges.",
                    },
                },
                "quantity": 1,
            }
        ],
    )

    subscription = _get_or_create_subscription_row(db, user.id)
    subscription.stripe_checkout_session_id = session.id
    db.commit()

    if not session.url:
        raise HTTPException(status_code=502, detail="Stripe did not return a checkout URL")
    return session.url, session.id


def _get_or_create_subscription_row(db: Session, user_id: str) -> Subscription:
    subscription = db.scalar(
        select(Subscription)
        .where(Subscription.user_id == user_id)
        .order_by(Subscription.created_at.desc())
        .limit(1)
    )
    if subscription is None:
        subscription = Subscription(user_id=user_id)
        db.add(subscription)
        db.flush()
    return subscription


def activate_subscription_from_checkout(
    db: Session,
    *,
    user_id: str,
    plan: SubscriptionPlan,
    stripe_customer_id: str | None,
    stripe_subscription_id: str | None,
    current_period_end: datetime | None,
) -> Subscription:
    subscription = _get_or_create_subscription_row(db, user_id)
    subscription.plan = plan
    subscription.status = SubscriptionStatus.active
    subscription.stripe_customer_id = stripe_customer_id
    subscription.stripe_subscription_id = stripe_subscription_id
    subscription.current_period_end = current_period_end or datetime.utcnow() + timedelta(days=30)
    db.commit()
    db.refresh(subscription)
    return subscription


def mark_subscription_cancelled(db: Session, stripe_subscription_id: str) -> None:
    subscription = db.scalar(
        select(Subscription).where(Subscription.stripe_subscription_id == stripe_subscription_id)
    )
    if subscription is None:
        return
    subscription.status = SubscriptionStatus.cancelled
    db.commit()


def handle_stripe_webhook(payload: bytes, signature: str | None, db: Session) -> dict:
    if not stripe_enabled():
        raise HTTPException(status_code=503, detail="Stripe payments are not configured")
    if not settings.stripe_webhook_secret:
        raise HTTPException(status_code=503, detail="Stripe webhook secret is not configured")
    if not signature:
        raise HTTPException(status_code=400, detail="Missing Stripe signature")

    _configure_stripe()
    try:
        event = stripe.Webhook.construct_event(payload, signature, settings.stripe_webhook_secret)
    except ValueError as error:
        raise HTTPException(status_code=400, detail="Invalid Stripe webhook payload") from error
    except stripe.error.SignatureVerificationError as error:
        raise HTTPException(status_code=400, detail="Invalid Stripe webhook signature") from error

    event_type = event["type"]
    data_object = event["data"]["object"]

    if event_type == "checkout.session.completed":
        metadata = data_object.get("metadata") or {}
        user_id = metadata.get("user_id") or data_object.get("client_reference_id")
        plan_value = metadata.get("plan")
        if not user_id or not plan_value:
            return {"status": "ignored", "reason": "missing metadata"}

        plan = SubscriptionPlan(plan_value)
        stripe_subscription_id = data_object.get("subscription")
        period_end = None
        if stripe_subscription_id:
            stripe_sub = stripe.Subscription.retrieve(stripe_subscription_id)
            period_end_ts = stripe_sub.get("current_period_end")
            if period_end_ts:
                period_end = datetime.utcfromtimestamp(period_end_ts)

        activate_subscription_from_checkout(
            db,
            user_id=user_id,
            plan=plan,
            stripe_customer_id=data_object.get("customer"),
            stripe_subscription_id=stripe_subscription_id,
            current_period_end=period_end,
        )
        return {"status": "activated", "user_id": user_id, "plan": plan_value}

    if event_type in {"customer.subscription.deleted", "customer.subscription.updated"}:
        stripe_subscription_id = data_object.get("id")
        status = data_object.get("status")
        if stripe_subscription_id and status in {"canceled", "unpaid", "incomplete_expired"}:
            mark_subscription_cancelled(db, stripe_subscription_id)
            return {"status": "cancelled", "subscription_id": stripe_subscription_id}

        if stripe_subscription_id and status == "active":
            subscription = db.scalar(
                select(Subscription).where(Subscription.stripe_subscription_id == stripe_subscription_id)
            )
            if subscription:
                period_end_ts = data_object.get("current_period_end")
                if period_end_ts:
                    subscription.current_period_end = datetime.utcfromtimestamp(period_end_ts)
                subscription.status = SubscriptionStatus.active
                db.commit()
            return {"status": "updated", "subscription_id": stripe_subscription_id}

    return {"status": "ignored", "event_type": event_type}
