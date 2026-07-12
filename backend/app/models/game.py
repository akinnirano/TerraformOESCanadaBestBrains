from datetime import datetime
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class GameSession(Base):
    __tablename__ = "game_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    player_id: Mapped[str] = mapped_column(String(120), index=True)
    group_id: Mapped[str | None] = mapped_column(String(120), index=True, nullable=True)
    player_name: Mapped[str] = mapped_column(String(160))
    level: Mapped[int] = mapped_column(Integer, default=4)
    stage: Mapped[str] = mapped_column(String(80), default="Forest Gate")
    score: Mapped[int] = mapped_column(Integer, default=0)
    speed: Mapped[int] = mapped_column(Integer, default=1)
    inventory: Mapped[dict] = mapped_column(JSON, default=dict)
    position: Mapped[dict] = mapped_column(JSON, default=lambda: {"x": 0, "y": 0, "z": 0})
    active_powerups: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ScoreEvent(Base):
    __tablename__ = "score_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(36), index=True)
    player_id: Mapped[str] = mapped_column(String(120), index=True)
    group_id: Mapped[str | None] = mapped_column(String(120), index=True, nullable=True)
    level: Mapped[int] = mapped_column(Integer)
    subject: Mapped[str] = mapped_column(String(120))
    question_id: Mapped[str] = mapped_column(String(160))
    is_correct: Mapped[bool] = mapped_column(Boolean)
    points: Mapped[int] = mapped_column(Integer)
    answer: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
