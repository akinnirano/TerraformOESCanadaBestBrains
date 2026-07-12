from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.game import GameSession, ScoreEvent
from app.schemas.game import AnswerValidationRequest, GameStatePayload, LeaderboardRow, StartGameRequest


STAGES = {
    4: "Forest Gate",
    5: "Deep Forest",
    6: "River Path",
    8: "Boat Boarding",
    9: "Navigator Island",
    10: "XR Hill",
}


def normalize_start_level(level: int) -> int:
    return max(4, level)


def create_game_session(db: Session, payload: StartGameRequest) -> GameSession:
    level = normalize_start_level(payload.start_level)
    session = GameSession(
        player_id=payload.player_id,
        group_id=payload.group_id,
        player_name=payload.player_name,
        level=level,
        stage=STAGES.get(level, "Forest Gate"),
        inventory={"keys": [], "badges": []},
        active_powerups={},
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def upsert_game_state(db: Session, payload: GameStatePayload) -> GameSession:
    session = db.get(GameSession, payload.session_id)
    if session is None:
        session = GameSession(id=payload.session_id, player_id=payload.player_id, group_id=payload.group_id, player_name=payload.player_id)
        db.add(session)
    session.player_id = payload.player_id
    session.group_id = payload.group_id
    session.level = payload.level
    session.stage = payload.stage
    session.score = payload.score
    session.speed = payload.speed
    session.position = payload.position
    session.inventory = payload.inventory
    session.active_powerups = payload.active_powerups
    db.commit()
    db.refresh(session)
    return session


def validate_answer(db: Session, payload: AnswerValidationRequest) -> tuple[GameSession, ScoreEvent, bool, list[str]]:
    session = db.get(GameSession, payload.session_id)
    if session is None:
        session = GameSession(
            id=payload.session_id,
            player_id=payload.player_id,
            group_id=payload.group_id,
            player_name=payload.player_id,
            level=normalize_start_level(payload.level),
            stage=STAGES.get(payload.level, "Forest Gate"),
        )
        db.add(session)

    expected = (payload.expected_answer or "").strip().casefold()
    submitted = payload.answer.strip().casefold()
    correct = bool(expected) and expected == submitted
    points = 120 if payload.level >= 8 and correct else 100 if correct else 0
    unlocked: list[str] = []

    if correct:
        session.score += points
        session.speed = min(session.speed + 1, 8)
        session.level = advance_level(session.level)
        session.stage = STAGES.get(session.level, "XR Hill")
        if payload.level >= 8:
            unlocked.append("boat_pass")
            inventory = dict(session.inventory or {})
            powerups = list(inventory.get("powerups", []))
            if "boat_pass" not in powerups:
                powerups.append("boat_pass")
            inventory["powerups"] = powerups
            session.inventory = inventory
            active = dict(session.active_powerups or {})
            active["boat_pass"] = True
            session.active_powerups = active
        if payload.subject.casefold() == "science" and payload.level >= 5:
            unlocked.append("animal_shield")
    else:
        session.speed = max(session.speed - 1, 1)

    score = ScoreEvent(
        session_id=session.id,
        player_id=payload.player_id,
        group_id=payload.group_id or session.group_id,
        level=payload.level,
        subject=payload.subject,
        question_id=payload.question_id,
        is_correct=correct,
        points=points,
        answer=payload.answer,
    )
    db.add(score)
    db.commit()
    db.refresh(session)
    db.refresh(score)
    return session, score, correct, unlocked


def advance_level(level: int) -> int:
    route = [4, 5, 6, 8, 9, 10]
    if level not in route:
        return 4
    index = route.index(level)
    return route[min(index + 1, len(route) - 1)]


def activate_powerup(db: Session, session_id: str, powerup: str) -> GameSession:
    session = db.get(GameSession, session_id)
    if session is None:
        raise ValueError("Game session not found")
    powerups = dict(session.active_powerups or {})
    inventory = dict(session.inventory or {})
    powerups[powerup] = True
    inventory.setdefault("powerups", [])
    if powerup not in inventory["powerups"]:
        inventory["powerups"].append(powerup)
    session.active_powerups = powerups
    session.inventory = inventory
    if powerup == "flying_carpet":
        session.speed = min(session.speed + 3, 10)
    if powerup == "forest_boat":
        session.speed = min(session.speed + 2, 10)
        session.stage = "River Path"
        position = dict(session.position or {})
        position["x"] = max(float(position.get("x", 0) or 0), 58)
        session.position = position
    db.commit()
    db.refresh(session)
    return session


def board_forest_boat(db: Session, session_id: str) -> GameSession:
    session = db.get(GameSession, session_id)
    if session is None:
        raise ValueError("Game session not found")
    inventory = dict(session.inventory or {})
    powerups = list(inventory.get("powerups", []))
    has_pass = "boat_pass" in powerups or bool((session.active_powerups or {}).get("boat_pass"))
    if session.level < 6 and not has_pass:
        raise ValueError("Reach level 6 or earn boat access before boarding.")
    if (session.active_powerups or {}).get("forest_boat"):
        return session
    return activate_powerup(db, session_id, "forest_boat")


def get_player_scores(db: Session, player_id: str) -> list[ScoreEvent]:
    return list(db.scalars(select(ScoreEvent).where(ScoreEvent.player_id == player_id).order_by(desc(ScoreEvent.created_at))).all())


def get_leaderboard(db: Session) -> list[LeaderboardRow]:
    rows = db.scalars(select(GameSession).order_by(desc(GameSession.score)).limit(25)).all()
    return [
        LeaderboardRow(
            player_id=row.player_id,
            player_name=row.player_name,
            group_id=row.group_id,
            score=row.score,
            level=row.level,
            stage=row.stage,
        )
        for row in rows
    ]
