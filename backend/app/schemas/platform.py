from pydantic import BaseModel, Field


class TutorHintRequest(BaseModel):
    player_id: str
    level: int
    subject: str
    prompt: str
    wrong_attempts: int = 0


class TutorHintResponse(BaseModel):
    hint: str
    explanation: str | None = None
    difficulty_adjustment: str = "maintain"
    source: str = "claude"


class LearningAnalysisRequest(BaseModel):
    player_id: str
    level: int
    subject: str
    recent_scores: list[bool] = Field(default_factory=list)


class LearningAnalysisResponse(BaseModel):
    mastery_level: str
    knowledge_gaps: list[str]
    recommended_subjects: list[str]
    next_difficulty: str
    narrative: str


class NPCDialogueRequest(BaseModel):
    npc_id: str = "forest_guide"
    level: int
    subject: str
    context: str = ""


class NPCDialogueResponse(BaseModel):
    npc_id: str
    dialogue: str
    quest_hint: str | None = None


class ScenarioRequest(BaseModel):
    player_id: str
    level: int
    region: str = "forest"
    subject: str


class ScenarioResponse(BaseModel):
    title: str
    narrative: str
    objective: str
    xr_mode: str = "holographic_panel"


class GameEventEffect(BaseModel):
    event_type: str
    severity: str = "medium"
    message: str
    duration_seconds: int = 0


class AnswerValidationResponseExtended(BaseModel):
    correct: bool
    points: int
    score: int
    speed: int
    stage: str
    level: int
    message: str
    unlocked_powerups: list[str] = Field(default_factory=list)
    rewards: list[GameEventEffect] = Field(default_factory=list)
    hazards: list[GameEventEffect] = Field(default_factory=list)


class MultiplayerJoinRequest(BaseModel):
    room_id: str
    player_id: str
    player_name: str
    group_id: str | None = None


class MultiplayerPlayerState(BaseModel):
    player_id: str
    player_name: str
    level: int = 4
    score: int = 0
    position: dict = Field(default_factory=lambda: {"x": 0, "y": 0, "z": 0})
    region: str = "forest"


class MultiplayerRoomState(BaseModel):
    room_id: str
    group_id: str | None = None
    players: list[MultiplayerPlayerState] = Field(default_factory=list)
    competition_mode: str = "collaborative"
    updated_at: str


class MultiplayerSyncRequest(BaseModel):
    room_id: str
    player: MultiplayerPlayerState


class MCPToolRequest(BaseModel):
    tool: str
    arguments: dict = Field(default_factory=dict)


class MCPToolResponse(BaseModel):
    tool: str
    result: dict
    agent: str = "mcp-coordinator"
