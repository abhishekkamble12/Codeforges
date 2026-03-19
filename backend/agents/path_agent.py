"""Agent 3: Adaptive learning path generation with grounded course assignment."""

import time
from typing import Any

from agents.state import OnboardingState
from core.logging import get_logger
from chains.path_chain import generate_learning_path

logger = get_logger("path_agent")


async def path_generator(state: OnboardingState) -> dict[str, Any]:
    """Generate an ordered learning path by assigning grounded courses to gaps.

    Builds a NetworkX DAG, performs topological sort, and matches each
    skill to a course from the catalog. Never invents courses.

    Args:
        state: Pipeline state with expanded_gaps and candidate_skills.

    Returns:
        State update with learning_modules list.
    """
    start = time.monotonic()
    logger.info(f"[path_generator] ENTER session={state.get('session_id', 'unknown')}")

    gaps = state.get("expanded_gaps", state.get("gaps", []))
    candidate_skills = state.get("candidate_skills", [])

    modules = await generate_learning_path(gaps, candidate_skills)

    elapsed = int((time.monotonic() - start) * 1000)
    logger.info(
        f"[path_generator] EXIT elapsed={elapsed}ms modules={len(modules)}"
    )

    return {
        "learning_modules": modules,
        "needs_regeneration": False,
    }
