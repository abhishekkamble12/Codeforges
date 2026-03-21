"""Master LangGraph StateGraph definition for the adaptive onboarding pipeline."""

import time
import uuid
from typing import Any

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from agents.state import OnboardingState
from agents.parser_agent import document_parser, skill_extractor, embedding_indexer
from agents.gap_agent import gap_analyzer, prerequisite_mapper
from agents.path_agent import path_generator
from agents.reasoning_agent import reasoning_tracer
from agents.validator_agent import hallucination_guard
from core.logging import get_logger

logger = get_logger("graph")


async def response_formatter(state: OnboardingState) -> dict[str, Any]:
    """Build the final LearningPath response object from accumulated state.

    Computes summary statistics including competency coverage, hours
    saved, and pipeline metadata.

    Args:
        state: Fully populated pipeline state.

    Returns:
        State update with the complete learning_path_response.
    """
    start_time = time.monotonic()
    logger.info(f"[response_formatter] ENTER session={state.get('session_id', 'unknown')}")

    modules = state.get("learning_modules", [])
    gap_analysis = state.get("gap_analysis", {})

    total_hours = sum(m["course"]["estimated_hours"] for m in modules)
    required_count = gap_analysis.get("required_skills_count", 0)
    matched_count = gap_analysis.get("matched_count", 0) or state.get("matched_count", 0)
    gap_count = len(state.get("gaps", []))

    coverage = (
        (matched_count / required_count * 100.0)
        if required_count > 0
        else 100.0
    )
    coverage = min(coverage, 100.0)

    redundant_pct = (
        (matched_count / required_count * 100.0) if required_count > 0 else 0.0
    )

    processing_time = int(
        (time.monotonic() * 1000) - state.get("processing_start_ms", time.monotonic() * 1000)
    )

    response = {
        "session_id": state.get("session_id", ""),
        "candidate_name": state.get("candidate_name", ""),
        "target_role": state.get("target_role", ""),
        "overall_readiness_score": int(round(coverage, 0)),
        "skills_gap_analysis": state.get("gaps", []),
        "analysis_summary": {
            "total_skills_found": gap_analysis.get("candidate_skills_count", len(state.get("candidate_skills", []))),
            "skills_matched": matched_count,
            "skills_gap": gap_count,
            "estimated_total_hours": round(total_hours, 1),
            "competency_coverage_percent": round(coverage, 1),
            "redundant_training_eliminated_percent": round(redundant_pct, 1),
        },
        "learning_pathway": modules,
        "learning_path": modules,
        "reasoning_summary": state.get("reasoning_summary", ""),
        "pipeline_metadata": {
            "groq_tokens_used": state.get("groq_tokens_used", 0),
            "processing_time_ms": processing_time,
            "langsmith_trace_url": "",
        },
    }

    elapsed = int((time.monotonic() - start_time) * 1000)
    logger.info(
        f"[response_formatter] EXIT elapsed={elapsed}ms "
        f"modules={len(modules)} hours={total_hours:.1f}"
    )

    return {"learning_path_response": response}


def _should_regenerate(state: OnboardingState) -> str:
    """Conditional edge: route back to path_generator if validation failed."""
    if state.get("needs_regeneration", False):
        logger.info("[conditional] Routing back to path_generator for regeneration")
        return "path_generator"
    return "response_formatter"


def build_graph() -> StateGraph:
    """Construct the full LangGraph pipeline with conditional routing.

    Node sequence:
        document_parser → skill_extractor → embedding_indexer →
        gap_analyzer → prerequisite_mapper → path_generator →
        reasoning_tracer → hallucination_guard →
        (conditional: response_formatter OR back to path_generator) → END

    Returns:
        Compiled StateGraph ready for invocation.
    """
    workflow = StateGraph(OnboardingState)

    workflow.add_node("document_parser", document_parser)
    workflow.add_node("skill_extractor", skill_extractor)
    workflow.add_node("embedding_indexer", embedding_indexer)
    workflow.add_node("gap_analyzer", gap_analyzer)
    workflow.add_node("prerequisite_mapper", prerequisite_mapper)
    workflow.add_node("path_generator", path_generator)
    workflow.add_node("reasoning_tracer", reasoning_tracer)
    workflow.add_node("hallucination_guard", hallucination_guard)
    workflow.add_node("response_formatter", response_formatter)

    workflow.set_entry_point("document_parser")

    workflow.add_edge("document_parser", "skill_extractor")
    workflow.add_edge("skill_extractor", "embedding_indexer")
    workflow.add_edge("embedding_indexer", "gap_analyzer")
    workflow.add_edge("gap_analyzer", "prerequisite_mapper")
    workflow.add_edge("prerequisite_mapper", "path_generator")
    workflow.add_edge("path_generator", "reasoning_tracer")
    workflow.add_edge("reasoning_tracer", "hallucination_guard")

    workflow.add_conditional_edges(
        "hallucination_guard",
        _should_regenerate,
        {
            "path_generator": "path_generator",
            "response_formatter": "response_formatter",
        },
    )

    workflow.add_edge("response_formatter", END)

    return workflow


def get_compiled_graph():
    """Return a compiled graph with MemorySaver checkpointing."""
    workflow = build_graph()
    memory = MemorySaver()
    return workflow.compile(checkpointer=memory)


async def run_pipeline(
    session_id: str,
    resume_storage_path: str,
    jd_storage_path: str,
    candidate_name: str,
    target_role: str,
    company: str = "",
) -> dict[str, Any]:
    """Execute the complete onboarding analysis pipeline.

    Args:
        session_id: Unique session identifier.
        resume_storage_path: Storage path for uploaded resume.
        jd_storage_path: Storage path for uploaded JD.
        candidate_name: Candidate's full name.
        target_role: Target job title.
        company: Target company.

    Returns:
        The final learning path response dict.
    """
    graph = get_compiled_graph()

    initial_state: OnboardingState = {
        "session_id": session_id,
        "candidate_name": candidate_name,
        "target_role": target_role,
        "company": company,
        "resume_storage_path": resume_storage_path,
        "jd_storage_path": jd_storage_path,
        "groq_tokens_used": 0,
        "processing_start_ms": int(time.monotonic() * 1000),
        "regeneration_count": 0,
        "needs_regeneration": False,
        "errors": [],
    }

    config = {"configurable": {"thread_id": session_id}}

    logger.info(f"[pipeline] Starting for session={session_id}")
    start = time.monotonic()

    final_state = await graph.ainvoke(initial_state, config)

    elapsed = int((time.monotonic() - start) * 1000)
    logger.info(f"[pipeline] Completed session={session_id} elapsed={elapsed}ms")

    response = final_state.get("learning_path_response", {})
    if "pipeline_metadata" in response:
        response["pipeline_metadata"]["processing_time_ms"] = elapsed

    return response
