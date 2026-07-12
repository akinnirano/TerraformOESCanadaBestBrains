from typing import TypedDict

from langgraph.graph import END, StateGraph

from app.schemas.game import Question
from app.services.llm import generate_question_with_claude
from app.services.question_source import fallback_question


class QuestionAgentState(TypedDict, total=False):
    level: int
    subject: str
    difficulty: str
    existing_question: Question | None
    generated_question: Question | None
    needs_generation: bool


def build_question_agent():
    workflow = StateGraph(QuestionAgentState)
    workflow.add_node("inspect", inspect_question_need)
    workflow.add_node("generate", generate_question)
    workflow.add_node("fallback", use_fallback)
    workflow.set_entry_point("inspect")
    workflow.add_conditional_edges(
        "inspect",
        route_generation,
        {"generate": "generate", "fallback": "fallback", "done": END},
    )
    workflow.add_edge("generate", END)
    workflow.add_edge("fallback", END)
    return workflow.compile()


def inspect_question_need(state: QuestionAgentState) -> QuestionAgentState:
    existing = state.get("existing_question")
    state["needs_generation"] = existing is None or existing.source == "fallback"
    return state


def route_generation(state: QuestionAgentState) -> str:
    if state.get("existing_question") and not state.get("needs_generation"):
        return "done"
    return "generate"


def generate_question(state: QuestionAgentState) -> QuestionAgentState:
    generated = generate_question_with_claude(
        state["level"],
        state["subject"],
        state.get("difficulty", "standard"),
    )
    if generated is None:
        return use_fallback(state)
    state["generated_question"] = generated
    return state


def use_fallback(state: QuestionAgentState) -> QuestionAgentState:
    state["generated_question"] = fallback_question(
        state["level"],
        state["subject"].casefold(),
        state.get("difficulty", "standard"),
    )
    return state


question_agent = build_question_agent()
