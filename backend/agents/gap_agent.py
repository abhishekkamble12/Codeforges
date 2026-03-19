"""Agent 2: Skill gap analysis with priority scoring and severity computation."""

import time
from typing import Any

from agents.state import OnboardingState
from core.logging import get_logger
from chains.gap_chain import analyze_skill_gaps

logger = get_logger("gap_agent")


async def gap_analyzer(state: OnboardingState) -> dict[str, Any]:
    """Compute skill gaps between candidate resume skills and JD requirements.

    Performs exact matching, semantic matching via embeddings, and scores
    each gap by severity (role_weight * (1 - candidate_level_score)).

    Args:
        state: Pipeline state with candidate_skills and required_skills.

    Returns:
        State updates with gap_analysis, gaps, and matched_count.
    """
    start = time.monotonic()
    logger.info(f"[gap_analyzer] ENTER session={state.get('session_id', 'unknown')}")

    candidate_skills = state.get("candidate_skills", [])
    required_skills = state.get("required_skills", [])

    all_required = list(required_skills)
    for pref in state.get("preferred_skills", []):
        pref_copy = dict(pref)
        pref_copy["role_weight"] = pref_copy.get("role_weight", 0.3) * 0.6
        all_required.append(pref_copy)

    gap_result = await analyze_skill_gaps(candidate_skills, all_required)

    elapsed = int((time.monotonic() - start) * 1000)
    logger.info(
        f"[gap_analyzer] EXIT elapsed={elapsed}ms "
        f"gaps={len(gap_result['gaps'])} "
        f"matched={gap_result['matched_count']}"
    )

    return {
        "gap_analysis": gap_result,
        "gaps": gap_result["gaps"],
        "matched_count": gap_result["matched_count"],
    }


async def prerequisite_mapper(state: OnboardingState) -> dict[str, Any]:
    """Resolve prerequisite DAG and expand gap list with missing prerequisites.

    Uses skill_graph.json to find all transitive prerequisites for each
    gap skill that the candidate doesn't already possess.

    Args:
        state: Pipeline state with gaps and candidate_skills.

    Returns:
        State update with expanded_gaps including prerequisite skills.
    """
    start = time.monotonic()
    logger.info(f"[prerequisite_mapper] ENTER session={state.get('session_id', 'unknown')}")

    from chains.path_chain import load_skill_graph
    import networkx as nx

    gaps = state.get("gaps", [])
    candidate_skills = state.get("candidate_skills", [])
    candidate_names = {s["name"].lower().strip() for s in candidate_skills}

    skill_graph = load_skill_graph()
    g = nx.DiGraph()
    for skill, prereqs in skill_graph.items():
        g.add_node(skill)
        for prereq in prereqs:
            g.add_node(prereq)
            g.add_edge(prereq, skill)

    expanded: list[dict[str, Any]] = list(gaps)
    existing_gap_names = {g["skill_name"].lower().strip() for g in gaps}

    for gap in gaps:
        skill = gap["skill_name"]
        if skill not in g:
            continue
        ancestors = nx.ancestors(g, skill)
        for anc in ancestors:
            anc_lower = anc.lower().strip()
            if anc_lower not in candidate_names and anc_lower not in existing_gap_names:
                expanded.append({
                    "skill_name": anc,
                    "gap_type": "missing",
                    "gap_severity": 0.3,
                    "required_proficiency": "intermediate",
                    "current_proficiency": None,
                    "role_weight": 0.3,
                    "onet_code": "",
                    "is_prerequisite": True,
                })
                existing_gap_names.add(anc_lower)

    elapsed = int((time.monotonic() - start) * 1000)
    logger.info(
        f"[prerequisite_mapper] EXIT elapsed={elapsed}ms "
        f"original_gaps={len(gaps)} expanded_gaps={len(expanded)}"
    )

    return {"expanded_gaps": expanded}
