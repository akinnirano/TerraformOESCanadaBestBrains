from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agents.orchestrator import education_orchestrator
from app.core.config import get_settings
from app.db.database import get_db
from app.db.graph import record_knowledge_gap, student_learning_path
from app.mcp.coordinator import dispatch_tool, list_tools
from app.schemas.platform import (
    LearningAnalysisRequest,
    MCPToolRequest,
    MCPToolResponse,
    MultiplayerJoinRequest,
    MultiplayerPlayerState,
    MultiplayerRoomState,
    MultiplayerSyncRequest,
    NPCDialogueRequest,
    NPCDialogueResponse,
    ScenarioRequest,
    ScenarioResponse,
    TutorHintRequest,
    TutorHintResponse,
)
from app.services.multiplayer import get_room, join_room, leaderboard_for_room, sync_player
from app.services.tutor import analyze_learning, generate_npc_dialogue, generate_scenario, provide_hint
from app.services.vector_memory import recall_learning_context

platform_router = APIRouter(tags=["platform"])


@platform_router.get("/platform/info")
def platform_info() -> dict:
    settings = get_settings()
    return {
        "name": settings.platform_name,
        "engines": ["Unity HDRP", "React WebXR", "FastAPI", "Neo4j", "Claude", "LangGraph", "MCP"],
        "deployment": ["WebGL", "Web", "VR", "XR", "MR"],
        "unity_webgl_url": settings.unity_webgl_url,
        "features": [
            "forest_exploration",
            "river_crossings",
            "boat_navigation",
            "flying_carpets",
            "wildlife_ai",
            "multiplayer",
            "adaptive_tutoring",
            "semantic_graph",
        ],
    }


@platform_router.post("/tutor/hint", response_model=TutorHintResponse)
def tutor_hint(payload: TutorHintRequest) -> TutorHintResponse:
    return provide_hint(payload)


@platform_router.post("/tutor/analyze", response_model=dict)
def tutor_analyze(payload: LearningAnalysisRequest) -> dict:
    return analyze_learning(payload).model_dump()


@platform_router.post("/tutor/scenario", response_model=ScenarioResponse)
def tutor_scenario(payload: ScenarioRequest) -> ScenarioResponse:
    return generate_scenario(payload)


@platform_router.post("/tutor/npc", response_model=NPCDialogueResponse)
def tutor_npc(payload: NPCDialogueRequest) -> NPCDialogueResponse:
    return generate_npc_dialogue(payload)


@platform_router.post("/ai/orchestrate")
def orchestrate(payload: dict) -> dict:
    state = education_orchestrator.invoke(payload)
    return state.get("result") or state


@platform_router.get("/ai/memory/{player_id}/{subject}")
def ai_memory(player_id: str, subject: str) -> dict:
    return {"memories": recall_learning_context(player_id, subject)}


@platform_router.post("/mcp/tools", response_model=MCPToolResponse)
async def mcp_tool(payload: MCPToolRequest, db: Session = Depends(get_db)) -> MCPToolResponse:
    return await dispatch_tool(payload, db)


@platform_router.get("/mcp/tools")
def mcp_tools() -> dict:
    return {"tools": list_tools()}


@platform_router.post("/multiplayer/join", response_model=MultiplayerRoomState)
def multiplayer_join(payload: MultiplayerJoinRequest) -> MultiplayerRoomState:
    player = MultiplayerPlayerState(
        player_id=payload.player_id,
        player_name=payload.player_name,
        level=4,
    )
    return join_room(payload.room_id, player, payload.group_id)


@platform_router.post("/multiplayer/sync", response_model=MultiplayerRoomState)
def multiplayer_sync(payload: MultiplayerSyncRequest) -> MultiplayerRoomState:
    return sync_player(payload.room_id, payload.player)


@platform_router.get("/multiplayer/rooms/{room_id}", response_model=MultiplayerRoomState)
def multiplayer_room(room_id: str) -> MultiplayerRoomState:
    room = get_room(room_id)
    if room is None:
        raise HTTPException(status_code=404, detail="Room not found")
    return room


@platform_router.get("/multiplayer/rooms/{room_id}/leaderboard")
def multiplayer_leaderboard(room_id: str) -> dict:
    return {
        "room_id": room_id,
        "leaderboard": [player.model_dump() for player in leaderboard_for_room(room_id)],
    }


@platform_router.get("/semantic/students/{player_id}/path/{level}")
def semantic_student_path(player_id: str, level: int) -> dict:
    return {"learning_path": student_learning_path(player_id, level)}


@platform_router.post("/semantic/students/{player_id}/gaps")
def semantic_record_gap(player_id: str, subject: str, level: int = 4) -> dict:
    record_knowledge_gap(player_id, subject, level)
    return {"recorded": True, "player_id": player_id, "subject": subject, "level": level}
