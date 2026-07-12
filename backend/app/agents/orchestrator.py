from typing import TypedDict

from langgraph.graph import END, StateGraph

from app.schemas.game import Question
from app.schemas.platform import LearningAnalysisRequest, ScenarioRequest, TutorHintRequest
from app.services.llm import generate_question_with_claude
from app.services.question_source import fallback_question
from app.services.tutor import analyze_learning, generate_scenario, provide_hint
from app.services.vector_memory import store_learning_memory


class OrchestratorState(TypedDict, total=False):
    task: str
    player_id: str
    level: int
    subject: str
    difficulty: str
    prompt: str
    wrong_attempts: int
    recent_scores: list[bool]
    region: str
    question: Question | None
    hint: dict | None
    analysis: dict | None
    scenario: dict | None
    result: dict | None


def build_orchestrator():
    graph = StateGraph(OrchestratorState)
    graph.add_node("route", route_task)
    graph.add_node("question", run_question_agent)
    graph.add_node("hint", run_hint_agent)
    graph.add_node("analysis", run_analysis_agent)
    graph.add_node("scenario", run_scenario_agent)
    graph.add_node("memory", persist_memory)
    graph.set_entry_point("route")
    graph.add_conditional_edges(
        "route",
        pick_agent,
        {
            "question": "question",
            "hint": "hint",
            "analysis": "analysis",
            "scenario": "scenario",
            "done": END,
        },
    )
    graph.add_edge("question", "memory")
    graph.add_edge("hint", END)
    graph.add_edge("analysis", END)
    graph.add_edge("scenario", END)
    graph.add_edge("memory", END)
    return graph.compile()


def route_task(state: OrchestratorState) -> OrchestratorState:
    return state


def pick_agent(state: OrchestratorState) -> str:
    task = state.get("task", "question")
    if task in {"question", "hint", "analysis", "scenario"}:
        return task
    return "done"


def run_question_agent(state: OrchestratorState) -> OrchestratorState:
    question = generate_question_with_claude(state["level"], state["subject"], state.get("difficulty", "standard"))
    if question is None:
        question = fallback_question(state["level"], state["subject"].casefold(), state.get("difficulty", "standard"))
    state["question"] = question
    state["result"] = {"question": question.model_dump()}
    return state


def run_hint_agent(state: OrchestratorState) -> OrchestratorState:
    hint = provide_hint(
        TutorHintRequest(
            player_id=state["player_id"],
            level=state["level"],
            subject=state["subject"],
            prompt=state.get("prompt", ""),
            wrong_attempts=state.get("wrong_attempts", 0),
        )
    )
    state["hint"] = hint.model_dump()
    state["result"] = state["hint"]
    return state


def run_analysis_agent(state: OrchestratorState) -> OrchestratorState:
    analysis = analyze_learning(
        LearningAnalysisRequest(
            player_id=state["player_id"],
            level=state["level"],
            subject=state["subject"],
            recent_scores=state.get("recent_scores", []),
        )
    )
    state["analysis"] = analysis.model_dump()
    state["result"] = state["analysis"]
    return state


def run_scenario_agent(state: OrchestratorState) -> OrchestratorState:
    scenario = generate_scenario(
        ScenarioRequest(
            player_id=state["player_id"],
            level=state["level"],
            region=state.get("region", "forest"),
            subject=state["subject"],
        )
    )
    state["scenario"] = scenario.model_dump()
    state["result"] = state["scenario"]
    return state


def persist_memory(state: OrchestratorState) -> OrchestratorState:
    question = state.get("question")
    if question and state.get("player_id"):
        store_learning_memory(
            state["player_id"],
            state["subject"],
            level=state["level"],
            correct=True,
            prompt=question.prompt,
            metadata={"task": state.get("task", "question"), "source": question.source},
        )
    return state


education_orchestrator = build_orchestrator()
