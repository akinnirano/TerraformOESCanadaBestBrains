import hashlib
import hmac
from datetime import datetime

from fastapi import Header, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.user import Subscription, SubscriptionPlan, SubscriptionStatus, User, UserRole
from app.schemas.user import SubscriptionCreate, SubscriptionUpdate, UserCreate


def normalize_username(username: str) -> str:
    cleaned = username.strip()
    if "@" in cleaned:
        return cleaned.casefold()
    digits = "".join(char for char in cleaned if char.isdigit())
    return digits or cleaned


def require_admin(x_role: str = Header(default="student"), x_user_id: str | None = Header(default=None)) -> dict:
    if x_role.casefold() != UserRole.admin.value:
        raise HTTPException(status_code=403, detail="Admin role required")
    return {"user_id": x_user_id, "role": UserRole.admin.value}


def create_user(db: Session, payload: UserCreate) -> User:
    phone = normalize_username(payload.phone) if payload.phone else None
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing is None and phone:
        existing = db.scalar(
            select(User).where(or_(User.phone == phone, User.email == f"{phone}@oescanada.ca")),
        )
    if existing:
        if payload.password:
            existing.password_hash = hash_password(payload.password)
        if payload.display_name:
            existing.display_name = payload.display_name
        db.commit()
        db.refresh(existing)
        return existing
    user = User(
        email=payload.email,
        phone=phone or payload.phone,
        display_name=payload.display_name,
        role=payload.role,
        password_hash=hash_password(payload.password) if payload.password else None,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def list_users(db: Session) -> list[User]:
    return list(db.scalars(select(User).order_by(User.created_at.desc())).all())


def authenticate_user(db: Session, username: str, password: str) -> tuple[User, Subscription | None]:
    normalized = normalize_username(username)
    clauses = [
        User.email == normalized,
        User.phone == normalized,
        User.email == username.strip(),
        User.phone == username.strip(),
    ]
    if normalized.isdigit():
        clauses.append(User.email == f"{normalized}@oescanada.ca")
    user = db.scalar(select(User).where(or_(*clauses)))
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    if user.password_hash is None:
        user.password_hash = hash_password(password)
        db.commit()
        db.refresh(user)
    elif not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    subscription = get_active_subscription(db, user.id)
    return user, subscription


def create_subscription(db: Session, payload: SubscriptionCreate) -> Subscription:
    if db.get(User, payload.user_id) is None:
        raise HTTPException(status_code=404, detail="User not found")
    subscription = Subscription(
        user_id=payload.user_id,
        plan=payload.plan,
        status=payload.status,
        current_period_end=payload.current_period_end,
    )
    db.add(subscription)
    db.commit()
    db.refresh(subscription)
    return subscription


def update_subscription(db: Session, subscription_id: str, payload: SubscriptionUpdate) -> Subscription:
    subscription = db.get(Subscription, subscription_id)
    if subscription is None:
        raise HTTPException(status_code=404, detail="Subscription not found")
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(subscription, field, value)
    db.commit()
    db.refresh(subscription)
    return subscription


def get_active_subscription(db: Session, user_id: str) -> Subscription | None:
    subscription = db.scalar(
        select(Subscription)
        .where(Subscription.user_id == user_id)
        .order_by(Subscription.created_at.desc())
        .limit(1)
    )
    if subscription is None:
        return None
    if subscription.status not in {SubscriptionStatus.active, SubscriptionStatus.trial}:
        return None
    if subscription.current_period_end and subscription.current_period_end < datetime.utcnow():
        return None
    return subscription


def require_active_subscription(db: Session, user_id: str) -> Subscription:
    subscription = get_active_subscription(db, user_id)
    if subscription is None:
        raise HTTPException(status_code=402, detail="Active subscription required")
    return subscription


def hash_password(password: str) -> str:
    digest = hashlib.sha256(password.encode("utf-8")).hexdigest()
    return f"sha256${digest}"


def verify_password(password: str, password_hash: str) -> bool:
    _, _, digest = password_hash.partition("$")
    candidate = hashlib.sha256(password.encode("utf-8")).hexdigest()
    return hmac.compare_digest(candidate, digest)


def upsert_user(
    db: Session,
    *,
    email: str,
    phone: str,
    display_name: str,
    role: UserRole,
    password: str,
) -> User:
    user = db.scalar(select(User).where((User.email == email) | (User.phone == phone)))
    if user is None:
        user = User(
            email=email,
            phone=phone,
            display_name=display_name,
            role=role,
            password_hash=hash_password(password),
        )
        db.add(user)
    else:
        user.email = email
        user.phone = phone
        user.display_name = display_name
        user.role = role
        user.password_hash = hash_password(password)
    db.commit()
    db.refresh(user)
    return user


def ensure_default_users(db: Session) -> None:
    upsert_user(
        db,
        email="5197102010@oescanada.ca",
        phone="5197102010",
        display_name="OES Student",
        role=UserRole.student,
        password="password",
    )

    admin = db.scalar(select(User).where((User.email == "admin@oescanada.ca") | (User.phone == "admin")))
    if admin is None:
        admin = User(
            email="admin@oescanada.ca",
            phone="admin",
            display_name="Akinniran Oke",
            role=UserRole.admin,
            password_hash=hash_password("admin"),
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)
    elif admin.password_hash is None:
        admin.password_hash = hash_password("admin")
        db.commit()

    subscription = db.scalar(select(Subscription).where(Subscription.user_id == admin.id))
    if subscription is None:
        db.add(
            Subscription(
                user_id=admin.id,
                plan=SubscriptionPlan.enterprise,
                status=SubscriptionStatus.active,
            )
        )
        db.commit()
