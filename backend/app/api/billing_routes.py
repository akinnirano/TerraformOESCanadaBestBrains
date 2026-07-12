from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.user import User
from app.schemas.billing import BillingConfig, CheckoutCreate, CheckoutSessionResponse
from app.schemas.user import SubscriptionRead
from app.services.stripe_billing import create_checkout_session, get_billing_config, handle_stripe_webhook, stripe_enabled
from app.services.users import get_active_subscription

router = APIRouter(prefix="/billing", tags=["billing"])


def require_user(x_user_id: str | None = Header(default=None), db: Session = Depends(get_db)) -> User:
    if not x_user_id:
        raise HTTPException(status_code=401, detail="X-User-Id header required")
    user = db.get(User, x_user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/config", response_model=BillingConfig)
def billing_config() -> BillingConfig:
    return get_billing_config()


@router.get("/subscription", response_model=SubscriptionRead | None)
def my_subscription(user: User = Depends(require_user), db: Session = Depends(get_db)) -> SubscriptionRead | None:
    subscription = get_active_subscription(db, user.id)
    return subscription


@router.post("/checkout", response_model=CheckoutSessionResponse)
def start_checkout(
    payload: CheckoutCreate,
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
) -> CheckoutSessionResponse:
    if not stripe_enabled():
        raise HTTPException(status_code=503, detail="Stripe payments are not configured. Set STRIPE_SECRET_KEY.")
    checkout_url, session_id = create_checkout_session(
        db,
        user=user,
        plan=payload.plan,
        success_url=payload.success_url,
        cancel_url=payload.cancel_url,
    )
    return CheckoutSessionResponse(checkout_url=checkout_url, session_id=session_id)


@router.post("/webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)) -> dict:
    payload = await request.body()
    signature = request.headers.get("stripe-signature")
    return handle_stripe_webhook(payload, signature, db)
