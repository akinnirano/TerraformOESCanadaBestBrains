from typing import Any, Callable

from sqlalchemy.orm import Session

from app.agents.orchestrator import education_orchestrator
from app.db.graph import recommend_subjects_for_level, student_learning_path
from app.schemas.platform import MCPToolRequest, MCPToolResponse
from app.schemas.platform import TutorHintRequest
from app.services.multiplayer import get_room, join_room, leaderboard_for_room
from app.services.question_source import fetch_question
from app.services.tutor import analyze_learning, generate_npc_dialogue, generate_scenario, provide_hint
from app.schemas.platform import (
    LearningAnalysisRequest,
    MCPToolRequest,
    MCPToolResponse,
    MultiplayerPlayerState,
    NPCDialogueRequest,
    ScenarioRequest,
)

ToolHandler = Callable[[dict[str, Any], Session | None], dict[str, Any]]


async def dispatch_tool(payload: MCPToolRequest, db: Session | None = None) -> MCPToolResponse:
    handler = TOOL_REGISTRY.get(payload.tool)
    if handler is None:
        return MCPToolResponse(tool=payload.tool, result={"error": f"Unknown tool: {payload.tool}"})
    result = await handler(payload.arguments, db)
    return MCPToolResponse(tool=payload.tool, result=result, agent="mcp-coordinator")


async def _tool_question(arguments: dict[str, Any], _: Session | None) -> dict[str, Any]:
    level = int(arguments.get("level", 4))
    subject = str(arguments.get("subject", "Mathematics"))
    difficulty = str(arguments.get("difficulty", "standard"))
    state = education_orchestrator.invoke(
        {
            "task": "question",
            "player_id": str(arguments.get("player_id", "anonymous")),
            "level": level,
            "subject": subject,
            "difficulty": difficulty,
        }
    )
    return state.get("result") or {}


async def _tool_hint(arguments: dict[str, Any], _: Session | None) -> dict[str, Any]:
    hint = provide_hint(
        TutorHintRequest(
            player_id=str(arguments.get("player_id", "anonymous")),
            level=int(arguments.get("level", 4)),
            subject=str(arguments.get("subject", "Mathematics")),
            prompt=str(arguments.get("prompt", "")),
            wrong_attempts=int(arguments.get("wrong_attempts", 0)),
        )
    )
    return hint.model_dump()


async def _tool_analysis(arguments: dict[str, Any], _: Session | None) -> dict[str, Any]:
    analysis = analyze_learning(
        LearningAnalysisRequest(
            player_id=str(arguments.get("player_id", "anonymous")),
            level=int(arguments.get("level", 4)),
            subject=str(arguments.get("subject", "Mathematics")),
            recent_scores=list(arguments.get("recent_scores", [])),
        )
    )
    return analysis.model_dump()


async def _tool_scenario(arguments: dict[str, Any], _: Session | None) -> dict[str, Any]:
    scenario = generate_scenario(
        ScenarioRequest(
            player_id=str(arguments.get("player_id", "anonymous")),
            level=int(arguments.get("level", 4)),
            region=str(arguments.get("region", "forest")),
            subject=str(arguments.get("subject", "Mathematics")),
        )
    )
    return scenario.model_dump()


async def _tool_npc(arguments: dict[str, Any], _: Session | None) -> dict[str, Any]:
    dialogue = generate_npc_dialogue(
        NPCDialogueRequest(
            npc_id=str(arguments.get("npc_id", "forest_guide")),
            level=int(arguments.get("level", 4)),
            subject=str(arguments.get("subject", "Mathematics")),
            context=str(arguments.get("context", "")),
        )
    )
    return dialogue.model_dump()


async def _tool_semantic_path(arguments: dict[str, Any], _: Session | None) -> dict[str, Any]:
    level = int(arguments.get("level", 4))
    player_id = str(arguments.get("player_id", "anonymous"))
    return {
        "subjects": recommend_subjects_for_level(level),
        "learning_path": student_learning_path(player_id, level),
    }


async def _tool_multiplayer_room(arguments: dict[str, Any], _: Session | None) -> dict[str, Any]:
    room_id = str(arguments.get("room_id", "default-room"))
    action = str(arguments.get("action", "get"))
    if action == "join":
        player = MultiplayerPlayerState(**arguments["player"])
        room = join_room(room_id, player, arguments.get("group_id"))
        return room.model_dump()
    room = get_room(room_id)
    if room is None:
        return {"room_id": room_id, "players": []}
    if action == "leaderboard":
        return {"room_id": room_id, "leaderboard": [player.model_dump() for player in leaderboard_for_room(room_id)]}
    return room.model_dump()


async def _tool_fetch_oes_question(arguments: dict[str, Any], _: Session | None) -> dict[str, Any]:
    level = int(arguments.get("level", 4))
    subject = str(arguments.get("subject", "Mathematics"))
    question = await fetch_question(level, subject, str(arguments.get("difficulty", "standard")))
    return question.model_dump()


TOOL_REGISTRY: dict[str, ToolHandler] = {
    "generate_question": _tool_question,
    "tutor_hint": _tool_hint,
    "analyze_learning": _tool_analysis,
    "generate_scenario": _tool_scenario,
    "npc_dialogue": _tool_npc,
    "semantic_learning_path": _tool_semantic_path,
    "multiplayer_room": _tool_multiplayer_room,
    "fetch_oes_question": _tool_fetch_oes_question,
}


def list_tools() -> list[dict[str, str]]:
    return [{"name": name, "description": name.replace("_", " ")} for name in TOOL_REGISTRY]
