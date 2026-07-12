from hashlib import sha1
from urllib.parse import urljoin

import httpx

from app.core.config import get_settings
from app.schemas.game import Question
from app.services.llm import generate_question_with_claude


settings = get_settings()

FALLBACK_BANK = {
    (4, "mathematics"): ("What is 12 x 8?", ["80", "88", "96", "108"], "96", "Multiplication: 12 x 8 = 96."),
    (4, "science"): ("Which part of a plant makes most of its food?", ["Root", "Leaf", "Stem", "Flower"], "Leaf", "Leaves make food using sunlight."),
    (5, "mathematics"): ("A forest path is 450 m long. You walk 180 m. How much is left?", ["170 m", "270 m", "320 m", "630 m"], "270 m", "450 - 180 = 270."),
    (5, "science"): ("What force pulls objects toward Earth?", ["Friction", "Gravity", "Magnetism", "Light"], "Gravity", "Gravity pulls objects toward Earth."),
    (6, "mathematics"): ("The river boat carries 6 students per trip. How many trips for 24 students?", ["3", "4", "5", "6"], "4", "24 divided by 6 is 4."),
    (8, "mathematics"): ("Solve for x: 3x + 5 = 20.", ["3", "5", "7", "15"], "5", "3x = 15, so x = 5."),
    (9, "navigation"): ("A compass points north. If you turn right, what direction do you face?", ["East", "West", "South", "Northwest"], "East", "Right from north is east."),
    (10, "science"): ("Which gas do plants absorb during photosynthesis?", ["Oxygen", "Nitrogen", "Carbon dioxide", "Hydrogen"], "Carbon dioxide", "Plants use carbon dioxide to make glucose."),
}


async def fetch_question(level: int, subject: str, difficulty: str = "standard") -> Question:
    normalized_subject = subject.casefold()
    external = await fetch_from_oes(level, normalized_subject)
    if external:
        return external

    ai_question = generate_question_with_claude(level, subject, difficulty)
    if ai_question:
        return ai_question

    return fallback_question(level, normalized_subject, difficulty)


async def fetch_from_oes(level: int, subject: str) -> Question | None:
    base_url = str(settings.oes_question_base_url)
    candidates = [
        f"api/v1/question/{level}/{subject}",
        f"questions/{level}/{subject}.json",
        f"question/{level}/{subject}",
    ]
    async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
        for path in candidates:
            try:
                response = await client.get(urljoin(base_url, path))
                response.raise_for_status()
                data = response.json()
                question = normalize_external_question(data, level, subject)
                if question:
                    return question
            except (httpx.HTTPError, ValueError, KeyError, TypeError):
                continue
    return None


def normalize_external_question(data: dict, level: int, subject: str) -> Question | None:
    if "question" in data and isinstance(data["question"], dict):
        data = data["question"]
    prompt = data.get("prompt") or data.get("question") or data.get("text")
    options = data.get("options") or data.get("choices") or []
    answer = data.get("answer") or data.get("correct_answer") or data.get("correct")
    if not prompt or not options or not answer:
        return None
    return Question(
        id=str(data.get("id") or stable_id(level, subject, prompt)),
        level=int(data.get("level") or level),
        subject=str(data.get("subject") or subject.title()),
        prompt=prompt,
        options=list(options),
        answer=str(answer),
        explanation=data.get("explanation"),
        difficulty=str(data.get("difficulty") or "standard"),
        source="oes",
    )


def fallback_question(level: int, subject: str, difficulty: str) -> Question:
    prompt, options, answer, explanation = FALLBACK_BANK.get(
        (level, subject),
        FALLBACK_BANK.get((level, "mathematics"), FALLBACK_BANK[(4, "mathematics")]),
    )
    return Question(
        id=stable_id(level, subject, prompt),
        level=level,
        subject=subject.title(),
        prompt=prompt,
        options=options,
        answer=answer,
        explanation=explanation,
        difficulty=difficulty,
        source="fallback",
    )


def stable_id(level: int, subject: str, prompt: str) -> str:
    digest = sha1(f"{level}:{subject}:{prompt}".encode("utf-8")).hexdigest()[:12]
    return f"q-{level}-{subject}-{digest}"
