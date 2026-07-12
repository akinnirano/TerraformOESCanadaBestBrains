from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()
engine = create_engine(
    settings.mysql_url,
    pool_pre_ping=True,
    pool_recycle=settings.mysql_pool_recycle_seconds,
    pool_size=settings.mysql_pool_size,
    max_overflow=settings.mysql_max_overflow,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from app.models.game import GameSession, ScoreEvent  # noqa: F401
    from app.models.user import Subscription, User  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _ensure_subscription_stripe_columns()


def _ensure_subscription_stripe_columns() -> None:
    inspector = inspect(engine)
    if "subscriptions" not in inspector.get_table_names():
        return
    existing = {column["name"] for column in inspector.get_columns("subscriptions")}
    additions = {
        "stripe_customer_id": "VARCHAR(255) NULL",
        "stripe_checkout_session_id": "VARCHAR(255) NULL",
        "stripe_subscription_id": "VARCHAR(255) NULL",
    }
    with engine.begin() as connection:
        for column_name, column_type in additions.items():
            if column_name not in existing:
                connection.execute(text(f"ALTER TABLE subscriptions ADD COLUMN {column_name} {column_type}"))
