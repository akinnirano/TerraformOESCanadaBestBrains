import hashlib
import json
from typing import Any

import httpx

from app.core.config import get_settings
from app.services.cache import cache_get, cache_set

settings = get_settings()
COLLECTION = "oes_learning_memory"


def _memory_key(player_id: str, subject: str) -> str:
    digest = hashlib.sha256(f"{player_id}:{subject}".encode()).hexdigest()[:16]
    return f"vector:memory:{digest}"


def store_learning_memory(
    player_id: str,
    subject: str,
    *,
    level: int,
    correct: bool,
    prompt: str,
    metadata: dict[str, Any] | None = None,
) -> None:
    payload = {
        "player_id": player_id,
        "subject": subject,
        "level": level,
        "correct": correct,
        "prompt": prompt[:500],
        "metadata": metadata or {},
    }
    cache_set(_memory_key(player_id, subject), payload, ttl_seconds=86400 * 14)
    if not settings.qdrant_url:
        return
    point_id = int(hashlib.sha256(f"{player_id}:{prompt}".encode()).hexdigest()[:12], 16)
    try:
        httpx.put(
            f"{settings.qdrant_url.rstrip('/')}/collections/{COLLECTION}/points",
            json={
                "points": [
                    {
                        "id": point_id,
                        "vector": _pseudo_vector(player_id, subject, level, correct),
                        "payload": payload,
                    }
                ]
            },
            timeout=settings.request_timeout_seconds,
        )
    except httpx.HTTPError:
        return


def recall_learning_context(player_id: str, subject: str, limit: int = 5) -> list[dict[str, Any]]:
    cached = cache_get(_memory_key(player_id, subject))
    if cached:
        return [cached]
    if not settings.qdrant_url:
        return []
    try:
        response = httpx.post(
            f"{settings.qdrant_url.rstrip('/')}/collections/{COLLECTION}/points/scroll",
            json={"filter": {"must": [{"key": "player_id", "match": {"value": player_id}}]}, "limit": limit},
            timeout=settings.request_timeout_seconds,
        )
        response.raise_for_status()
        points = response.json().get("result", {}).get("points", [])
        return [point.get("payload", {}) for point in points]
    except httpx.HTTPError:
        return []


def ensure_collection() -> None:
    if not settings.qdrant_url:
        return
    try:
        httpx.put(
            f"{settings.qdrant_url.rstrip('/')}/collections/{COLLECTION}",
            json={"vectors": {"size": 16, "distance": "Cosine"}},
            timeout=settings.request_timeout_seconds,
        )
    except httpx.HTTPError:
        return


def _pseudo_vector(player_id: str, subject: str, level: int, correct: bool) -> list[float]:
    seed = json.dumps({"player_id": player_id, "subject": subject, "level": level, "correct": correct})
    digest = hashlib.sha256(seed.encode()).digest()
    return [((digest[index % len(digest)] / 255.0) * 2.0) - 1.0 for index in range(16)]
