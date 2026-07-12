import json
from datetime import datetime, timezone

from app.schemas.platform import MultiplayerPlayerState, MultiplayerRoomState
from app.services.cache import cache_get, cache_set

ROOM_TTL = 3600


def _room_key(room_id: str) -> str:
    return f"multiplayer:room:{room_id}"


def join_room(room_id: str, player: MultiplayerPlayerState, group_id: str | None = None) -> MultiplayerRoomState:
    existing = cache_get(_room_key(room_id)) or {"room_id": room_id, "group_id": group_id, "players": [], "competition_mode": "collaborative"}
    players = [MultiplayerPlayerState(**entry) for entry in existing.get("players", [])]
    players = [entry for entry in players if entry.player_id != player.player_id]
    players.append(player)
    room = MultiplayerRoomState(
        room_id=room_id,
        group_id=group_id or existing.get("group_id"),
        players=players,
        competition_mode=existing.get("competition_mode", "collaborative"),
        updated_at=datetime.now(timezone.utc).isoformat(),
    )
    cache_set(_room_key(room_id), json.loads(room.model_dump_json()), ttl_seconds=ROOM_TTL)
    return room


def sync_player(room_id: str, player: MultiplayerPlayerState) -> MultiplayerRoomState:
    return join_room(room_id, player)


def get_room(room_id: str) -> MultiplayerRoomState | None:
    existing = cache_get(_room_key(room_id))
    if not existing:
        return None
    return MultiplayerRoomState(**existing)


def leaderboard_for_room(room_id: str) -> list[MultiplayerPlayerState]:
    room = get_room(room_id)
    if room is None:
        return []
    return sorted(room.players, key=lambda player: player.score, reverse=True)
