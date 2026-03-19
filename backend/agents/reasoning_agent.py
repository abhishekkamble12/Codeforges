"""Agent 4: Reasoning trace generation for every learning module."""

import time
from typing import Any

from agents.state import OnboardingState
from core.logging import get_logger
from chains.reasoning_chain import generate_reasoning_trace, generate_path_summary

logger = get_logger("reasoning_agent")


async def reasoning_tracer(state: OnboardingState) -> dict[str, Any]:
    """Generate a 'why learn this?' justification for every module.

    Calls the LLM once per module with candidate context. Also generates
    an overall learning path summary narrative.

    Args:
        state: Pipeline state with learning_modules and candidate info.

    Returns:
        State updates with reasoning-enriched modules and summary.
    """
    start = time.monotonic()
    logger.info(f"[reasoning_tracer] ENTER session={state.get('session_id', 'unknown')}")

    modules = state.get("learning_modules", [])
    candidate_name = state.get("candidate_name", "Candidate")
    target_role = state.get("target_role", "Target Role")
    company = state.get("company", "the company")
    existing_skills = [s["name"] for s in state.get("candidate_skills", [])]

    groq_tokens = state.get("groq_tokens_used", 0)
    bedrock_tokens = state.get("bedrock_tokens_used", 0)

    for module in modules:
        result = await generate_reasoning_trace(
            candidate_name=candidate_name,
            job_title=target_role,
            company=company,
            existing_skills=existing_skills,
            gap_skill=module["skill_name"],
        )
        module["reasoning_trace"] = result["reasoning"]

        usage = result.get("usage", {})
        total = usage.get("total_tokens", 0)
        if result.get("provider") == "bedrock":
            bedrock_tokens += total
        else:
            groq_tokens += total

    total_hours = sum(m["course"]["estimated_hours"] for m in modules)
    top_gaps = [m["skill_name"] for m in modules[:5]]

    summary_result = await generate_path_summary(
        candidate_name=candidate_name,
        job_title=target_role,
        company=company,
        total_modules=len(modules),
        total_hours=total_hours,
        top_gaps=top_gaps,
    )

    usage = summary_result.get("usage", {})
    total = usage.get("total_tokens", 0)
    if summary_result.get("provider") == "bedrock":
        bedrock_tokens += total
    else:
        groq_tokens += total

    elapsed = int((time.monotonic() - start) * 1000)
    logger.info(
        f"[reasoning_tracer] EXIT elapsed={elapsed}ms modules_traced={len(modules)}"
    )

    return {
        "learning_modules": modules,
        "reasoning_summary": summary_result["summary"],
        "groq_tokens_used": groq_tokens,
        "bedrock_tokens_used": bedrock_tokens,
    }
