from app.schemas.game import Question
from app.services.cache import cache_get, cache_set

_answers: dict[str, str] = {}


def remember_answer(question: Question) -> None:
    if question.answer:
        _answers[question.id] = question.answer
        cache_set(f"answer:{question.id}", question.answer, ttl_seconds=900)


def get_answer(question_id: str) -> str | None:
    cached = cache_get(f"answer:{question_id}")
    return cached or _answers.get(question_id)


def hide_answer(question: Question) -> Question:
    return question.model_copy(update={"answer": None})
