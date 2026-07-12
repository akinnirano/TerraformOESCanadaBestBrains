from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.agents.question_agent import question_agent
from app.db.database import get_db
from app.db.graph import initialize_semantic_graph, recommend_subjects_for_level, record_knowledge_gap
from app.models.user import UserRole
from app.schemas.game import (
    AnswerValidationRequest,
    AnswerValidationResponse,
    GameStatePayload,
    LeaderboardRow,
    PowerUpRequest,
    Question,
    StartGameRequest,
)
from app.schemas.user import AuthSession, LoginRequest, SubscriptionCreate, SubscriptionRead, SubscriptionUpdate, UserCreate, UserRead
from app.services.cache import cache_get, cache_set
from app.services.game_engine import (
    activate_powerup,
    board_forest_boat,
    create_game_session,
    get_leaderboard,
    get_player_scores,
    upsert_game_state,
    validate_answer,
)
from app.services.game_events import hazards_for_incorrect, rewards_for_correct
from app.services.question_cache import get_answer, hide_answer, remember_answer
from app.services.question_source import fetch_question
from app.services.vector_memory import store_learning_memory
from app.services.users import (
    authenticate_user,
    create_subscription,
    create_user,
    list_users,
    normalize_username,
    require_active_subscription,
    require_admin,
    update_subscription,
)

router = APIRouter()


@router.post("/auth/login", response_model=AuthSession)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthSession:
    user, subscription = authenticate_user(
        db,
        normalize_username(payload.username),
        payload.password.strip(),
    )
    token = f"demo-token:{user.id}:{user.role.value}"
    return AuthSession(user=user, subscription=subscription, token=token)


@router.post("/game/start", response_model=GameStatePayload)
def start_game(payload: StartGameRequest, db: Session = Depends(get_db)) -> GameStatePayload:
    session = create_game_session(db, payload)
    return GameStatePayload(
        session_id=session.id,
        player_id=session.player_id,
        group_id=session.group_id,
        level=session.level,
        stage=session.stage,
        score=session.score,
        speed=session.speed,
        position=session.position,
        inventory=session.inventory,
        active_powerups=session.active_powerups,
    )


@router.post("/game/state", response_model=GameStatePayload)
def save_or_load_state(payload: GameStatePayload, db: Session = Depends(get_db)) -> GameStatePayload:
    session = upsert_game_state(db, payload)
    return GameStatePayload(
        session_id=session.id,
        player_id=session.player_id,
        group_id=session.group_id,
        level=session.level,
        stage=session.stage,
        score=session.score,
        speed=session.speed,
        position=session.position,
        inventory=session.inventory,
        active_powerups=session.active_powerups,
    )


@router.get("/question/{level}/{subject}", response_model=Question)
async def get_question(
    level: int,
    subject: str,
    difficulty: str = "standard",
    x_user_id: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> Question:
    if level >= 8 and x_user_id:
        require_active_subscription(db, x_user_id)

    cache_key = f"question:{level}:{subject.casefold()}:{difficulty}"
    cached_question = cache_get(cache_key)
    if cached_question:
        return Question(**cached_question)

    question = await fetch_question(level, subject, difficulty)
    if question.source == "fallback":
        state = question_agent.invoke(
            {"level": level, "subject": subject, "difficulty": difficulty, "existing_question": question}
        )
        question = state.get("generated_question") or question
    remember_answer(question)
    public_question = hide_answer(question)
    cache_set(cache_key, public_question.model_dump(), ttl_seconds=180)
    return public_question


@router.post("/answer/validate", response_model=AnswerValidationResponse)
def validate_player_answer(payload: AnswerValidationRequest, db: Session = Depends(get_db)) -> AnswerValidationResponse:
    expected_answer = payload.expected_answer or get_answer(payload.question_id)
    if expected_answer is None:
        raise HTTPException(status_code=404, detail="Question answer key is no longer available. Fetch the question again.")
    session, score_event, correct, unlocked = validate_answer(
        db,
        payload.model_copy(update={"expected_answer": expected_answer}),
    )
    store_learning_memory(
        payload.player_id,
        payload.subject,
        level=payload.level,
        correct=correct,
        prompt=payload.prompt,
        metadata={"question_id": payload.question_id},
    )
    if not correct:
        record_knowledge_gap(payload.player_id, payload.subject, payload.level)
    rewards = [effect.model_dump() for effect in rewards_for_correct(payload.level, payload.subject, unlocked)] if correct else []
    hazards = [effect.model_dump() for effect in hazards_for_incorrect(payload.level, payload.subject)] if not correct else []
    return AnswerValidationResponse(
        correct=correct,
        points=score_event.points,
        score=session.score,
        speed=session.speed,
        stage=session.stage,
        level=session.level,
        message="Correct. The path opens and your team moves faster." if correct else "Try again. Wildlife and storms slow your progress.",
        unlocked_powerups=unlocked,
        rewards=rewards,
        hazards=hazards,
    )


@router.get("/scores/{player_id}")
def scores(player_id: str, db: Session = Depends(get_db)) -> list[dict]:
    return [
        {
            "question_id": event.question_id,
            "level": event.level,
            "subject": event.subject,
            "correct": bool(event.is_correct),
            "points": event.points,
            "created_at": event.created_at.isoformat(),
        }
        for event in get_player_scores(db, player_id)
    ]


@router.get("/leaderboard", response_model=list[LeaderboardRow])
def leaderboard(db: Session = Depends(get_db)) -> list[LeaderboardRow]:
    cache_key = "leaderboard:top25"
    cached = cache_get(cache_key)
    if cached:
        return [LeaderboardRow(**row) for row in cached]
    rows = get_leaderboard(db)
    cache_set(cache_key, [row.model_dump() for row in rows], ttl_seconds=30)
    return rows


@router.post("/carpet/unlock", response_model=GameStatePayload)
def unlock_flying_carpet(payload: PowerUpRequest, db: Session = Depends(get_db)) -> GameStatePayload:
    if not payload.answer_correct:
        raise HTTPException(status_code=403, detail="A tough question must be solved before unlocking the flying carpet.")
    require_active_subscription(db, payload.player_id)
    session = activate_powerup(db, payload.session_id, "flying_carpet")
    return GameStatePayload(
        session_id=session.id,
        player_id=session.player_id,
        group_id=session.group_id,
        level=session.level,
        stage=session.stage,
        score=session.score,
        speed=session.speed,
        position=session.position,
        inventory=session.inventory,
        active_powerups=session.active_powerups,
    )


@router.post("/boat/board", response_model=GameStatePayload)
def board_boat(payload: PowerUpRequest, db: Session = Depends(get_db)) -> GameStatePayload:
    try:
        session = board_forest_boat(db, payload.session_id)
    except ValueError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    return GameStatePayload(
        session_id=session.id,
        player_id=session.player_id,
        group_id=session.group_id,
        level=session.level,
        stage=session.stage,
        score=session.score,
        speed=session.speed,
        position=session.position,
        inventory=session.inventory,
        active_powerups=session.active_powerups,
    )


@router.post("/shield/activate", response_model=GameStatePayload)
def activate_shield(payload: PowerUpRequest, db: Session = Depends(get_db)) -> GameStatePayload:
    if payload.subject.casefold() != "science" or not payload.answer_correct:
        raise HTTPException(status_code=403, detail="A correct science answer is required to activate the animal shield.")
    require_active_subscription(db, payload.player_id)
    session = activate_powerup(db, payload.session_id, "animal_shield")
    return GameStatePayload(
        session_id=session.id,
        player_id=session.player_id,
        group_id=session.group_id,
        level=session.level,
        stage=session.stage,
        score=session.score,
        speed=session.speed,
        position=session.position,
        inventory=session.inventory,
        active_powerups=session.active_powerups,
    )


@router.post("/semantic/bootstrap")
def bootstrap_semantic_graph() -> dict:
    initialize_semantic_graph()
    return {"status": "ok", "message": "Neo4j semantic graph initialized"}


@router.get("/semantic/level/{level}/subjects")
def level_subjects(level: int) -> dict:
    return {"level": level, "subjects": recommend_subjects_for_level(level)}


@router.post("/users", response_model=UserRead)
def register_user(payload: UserCreate, db: Session = Depends(get_db)) -> UserRead:
    return create_user(db, payload.model_copy(update={"role": UserRole.student}))


@router.get("/admin/users", response_model=list[UserRead])
def admin_users(_: dict = Depends(require_admin), db: Session = Depends(get_db)) -> list[UserRead]:
    return list_users(db)


@router.post("/admin/subscriptions", response_model=SubscriptionRead)
def admin_create_subscription(
    payload: SubscriptionCreate,
    _: dict = Depends(require_admin),
    db: Session = Depends(get_db),
) -> SubscriptionRead:
    return create_subscription(db, payload)


@router.patch("/admin/subscriptions/{subscription_id}", response_model=SubscriptionRead)
def admin_update_subscription(
    subscription_id: str,
    payload: SubscriptionUpdate,
    _: dict = Depends(require_admin),
    db: Session = Depends(get_db),
) -> SubscriptionRead:
    return update_subscription(db, subscription_id, payload)
