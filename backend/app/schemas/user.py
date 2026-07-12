from datetime import datetime

from pydantic import BaseModel, EmailStr

from app.models.user import SubscriptionPlan, SubscriptionStatus, UserRole


class UserCreate(BaseModel):
    email: EmailStr
    display_name: str
    phone: str | None = None
    password: str | None = None
    role: UserRole = UserRole.student


class UserRead(BaseModel):
    id: str
    email: EmailStr
    phone: str | None
    display_name: str
    role: UserRole

    model_config = {"from_attributes": True}


class SubscriptionCreate(BaseModel):
    user_id: str
    plan: SubscriptionPlan = SubscriptionPlan.free
    status: SubscriptionStatus = SubscriptionStatus.trial
    current_period_end: datetime | None = None


class SubscriptionRead(BaseModel):
    id: str
    user_id: str
    plan: SubscriptionPlan
    status: SubscriptionStatus
    current_period_end: datetime | None

    model_config = {"from_attributes": True}


class SubscriptionUpdate(BaseModel):
    plan: SubscriptionPlan | None = None
    status: SubscriptionStatus | None = None
    current_period_end: datetime | None = None


class LoginRequest(BaseModel):
    username: str
    password: str


class AuthSession(BaseModel):
    user: UserRead
    subscription: SubscriptionRead | None = None
    token: str
