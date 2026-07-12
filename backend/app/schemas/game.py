from pydantic import BaseModel, Field


class StartGameRequest(BaseModel):
    player_id: str
    player_name: str
    group_id: str | None = None
    start_level: int = Field(default=4, ge=1, le=10)


class GameStatePayload(BaseModel):
    session_id: str
    player_id: str
    group_id: str | None = None
    level: int = 4
    stage: str = "Forest Gate"
    score: int = 0
    speed: int = 1
    position: dict = Field(default_factory=lambda: {"x": 0, "y": 0, "z": 0})
    inventory: dict = Field(default_factory=dict)
    active_powerups: dict = Field(default_factory=dict)


class Question(BaseModel):
    id: str
    level: int
    subject: str
    prompt: str
    options: list[str]
    answer: str | None = None
    explanation: str | None = None
    difficulty: str = "standard"
    source: str = "fallback"


class AnswerValidationRequest(BaseModel):
    session_id: str
    player_id: str
    question_id: str
    level: int
    subject: str
    prompt: str
    answer: str
    expected_answer: str | None = None
    group_id: str | None = None


class AnswerValidationResponse(BaseModel):
    correct: bool
    points: int
    score: int
    speed: int
    stage: str
    level: int
    message: str
    unlocked_powerups: list[str] = Field(default_factory=list)
    rewards: list[dict] = Field(default_factory=list)
    hazards: list[dict] = Field(default_factory=list)


class PowerUpRequest(BaseModel):
    session_id: str
    player_id: str
    subject: str = "Science"
    answer_correct: bool = False


class LeaderboardRow(BaseModel):
    player_id: str
    player_name: str
    group_id: str | None
    score: int
    level: int
    stage: str
