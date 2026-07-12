from pydantic import BaseModel, Field

from app.models.user import SubscriptionPlan


class BillingPlan(BaseModel):
    plan: SubscriptionPlan
    label: str
    amount_cents: int
    currency: str
    interval: str


class BillingConfig(BaseModel):
    enabled: bool
    publishable_key: str | None = None
    currency: str = "cad"
    plans: list[BillingPlan] = Field(default_factory=list)


class CheckoutCreate(BaseModel):
    plan: SubscriptionPlan
    success_url: str | None = None
    cancel_url: str | None = None


class CheckoutSessionResponse(BaseModel):
    checkout_url: str
    session_id: str
