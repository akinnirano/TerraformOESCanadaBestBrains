import json

from anthropic import Anthropic

from app.core.config import get_settings
from app.schemas.game import Question


settings = get_settings()


def generate_question_with_claude(level: int, subject: str, difficulty: str = "standard") -> Question | None:
    if not settings.anthropic_api_key:
        return None

    client = Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.create(
        model=settings.claude_model,
        max_tokens=700,
        temperature=0.4,
        messages=[
            {
                "role": "user",
                "content": (
                    "Create one JSON multiple-choice question for OESCanada Education Forest. "
                    f"School level: {level}. Subject: {subject}. Difficulty: {difficulty}. "
                    "Return only JSON with keys id, level, subject, prompt, options, answer, explanation, difficulty."
                ),
            }
        ],
    )
    text = response.content[0].text if response.content else ""
    try:
        data = json.loads(text)
        data["source"] = "claude"
        return Question(**data)
    except (json.JSONDecodeError, ValueError, KeyError):
        return None
