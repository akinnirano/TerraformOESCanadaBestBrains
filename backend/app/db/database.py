from collections.abc import Generator

from sqlalchemy import create_engine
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
