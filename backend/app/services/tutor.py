import json

from anthropic import Anthropic

from app.core.config import get_settings
from app.db.graph import recommend_subjects_for_level
from app.schemas.platform import (
    LearningAnalysisRequest,
    LearningAnalysisResponse,
    NPCDialogueRequest,
    NPCDialogueResponse,
    ScenarioRequest,
    ScenarioResponse,
    TutorHintRequest,
    TutorHintResponse,
)
from app.services.vector_memory import recall_learning_context

settings = get_settings()


def provide_hint(payload: TutorHintRequest) -> TutorHintResponse:
    memory = recall_learning_context(payload.player_id, payload.subject)
    if not settings.anthropic_api_key:
        return TutorHintResponse(
            hint="Break the problem into smaller steps and identify what the question is asking first.",
            explanation="Adaptive tutoring is offline without ANTHROPIC_API_KEY.",
            difficulty_adjustment="maintain",
            source="fallback",
        )
    client = Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.create(
        model=settings.claude_model,
        max_tokens=500,
        temperature=0.3,
        messages=[
            {
                "role": "user",
                "content": (
                    "You are an OESCanada Education Forest tutor. Provide a short hint without revealing the answer. "
                    f"Level {payload.level}, subject {payload.subject}. Question: {payload.prompt}. "
                    f"Wrong attempts: {payload.wrong_attempts}. Memory: {json.dumps(memory)}. "
                    "Return JSON with keys hint, explanation, difficulty_adjustment."
                ),
            }
        ],
    )
    text = response.content[0].text if response.content else ""
    try:
        data = json.loads(text)
        return TutorHintResponse(source="claude", **data)
    except (json.JSONDecodeError, TypeError, ValueError):
        return TutorHintResponse(hint=text[:240] or "Review the core concept and try again.", source="claude")


def analyze_learning(payload: LearningAnalysisRequest) -> LearningAnalysisResponse:
    accuracy = sum(1 for item in payload.recent_scores if item) / max(len(payload.recent_scores), 1)
    gaps = []
    if accuracy < 0.5:
        gaps.append(f"{payload.subject} fundamentals")
    if payload.level >= 8 and accuracy < 0.7:
        gaps.append("navigation reasoning")
    recommended = recommend_subjects_for_level(payload.level) or [payload.subject]
    next_difficulty = "easier" if accuracy < 0.45 else "harder" if accuracy > 0.85 else "maintain"
    mastery = "developing" if accuracy < 0.6 else "proficient" if accuracy < 0.85 else "advanced"
    narrative = (
        f"Student is {mastery} in {payload.subject} at level {payload.level}. "
        f"Recommended focus: {', '.join(gaps or recommended)}."
    )
    return LearningAnalysisResponse(
        mastery_level=mastery,
        knowledge_gaps=gaps or recommended[:2],
        recommended_subjects=recommended,
        next_difficulty=next_difficulty,
        narrative=narrative,
    )


def generate_npc_dialogue(payload: NPCDialogueRequest) -> NPCDialogueResponse:
    if not settings.anthropic_api_key:
        return NPCDialogueResponse(
            npc_id=payload.npc_id,
            dialogue="The forest remembers every learner. Solve the next puzzle to unlock the river path.",
            quest_hint="Look for mathematics markers near the stream.",
        )
    client = Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.create(
        model=settings.claude_model,
        max_tokens=350,
        temperature=0.6,
        messages=[
            {
                "role": "user",
                "content": (
                    f"Write short in-character NPC dialogue for {payload.npc_id} in OESCanada Education Forest. "
                    f"Level {payload.level}, subject {payload.subject}. Context: {payload.context}. "
                    "Return JSON with dialogue and quest_hint."
                ),
            }
        ],
    )
    text = response.content[0].text if response.content else ""
    try:
        data = json.loads(text)
        return NPCDialogueResponse(npc_id=payload.npc_id, **data)
    except (json.JSONDecodeError, TypeError, ValueError):
        return NPCDialogueResponse(npc_id=payload.npc_id, dialogue=text[:280], quest_hint=None)


def generate_scenario(payload: ScenarioRequest) -> ScenarioResponse:
    title = f"{payload.region.title()} Challenge — Level {payload.level}"
    narrative = (
        f"A {payload.subject.lower()} puzzle appears in the {payload.region}. "
        "Collaborate with your team, cross the river, and unlock the XR hill."
    )
    if settings.anthropic_api_key:
        client = Anthropic(api_key=settings.anthropic_api_key)
        response = client.messages.create(
            model=settings.claude_model,
            max_tokens=400,
            temperature=0.7,
            messages=[
                {
                    "role": "user",
                    "content": (
                        "Create a short educational game scenario for OESCanada Education Forest. "
                        f"Region={payload.region}, level={payload.level}, subject={payload.subject}. "
                        "Return JSON with title, narrative, objective, xr_mode."
                    ),
                }
            ],
        )
        text = response.content[0].text if response.content else ""
        try:
            data = json.loads(text)
            return ScenarioResponse(**data)
        except (json.JSONDecodeError, TypeError, ValueError):
            pass
    return ScenarioResponse(
        title=title,
        narrative=narrative,
        objective=f"Solve the {payload.subject} puzzle to advance.",
        xr_mode="holographic_panel",
    )
