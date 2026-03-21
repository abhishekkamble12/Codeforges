"""LangChain chain for adaptive learning path generation using DAG topological sort."""

import json
import uuid
from pathlib import Path
from typing import Any

import networkx as nx

from core.logging import get_logger
from services.youtube_service import search_youtube_course

logger = get_logger("path_chain")

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

_skill_graph: dict[str, list[str]] | None = None
_course_catalog: list[dict[str, Any]] | None = None


def load_skill_graph() -> dict[str, list[str]]:
    """Load the skill prerequisite DAG from skill_graph.json."""
    global _skill_graph
    if _skill_graph is None:
        path = DATA_DIR / "skill_graph.json"
        with open(path, "r", encoding="utf-8") as f:
            _skill_graph = json.load(f)
        logger.info(f"Loaded skill graph with {len(_skill_graph)} nodes")
    return _skill_graph


def load_course_catalog() -> list[dict[str, Any]]:
    """Load the grounded course catalog from course_catalog.json."""
    global _course_catalog
    if _course_catalog is None:
        path = DATA_DIR / "course_catalog.json"
        with open(path, "r", encoding="utf-8") as f:
            _course_catalog = json.load(f)
        logger.info(f"Loaded course catalog with {len(_course_catalog)} entries")
    return _course_catalog


def _build_digraph(skill_graph: dict[str, list[str]]) -> nx.DiGraph:
    """Build a NetworkX directed graph from the adjacency-list skill graph.

    Edges point from prerequisite → dependent skill.
    """
    g = nx.DiGraph()
    for skill, prereqs in skill_graph.items():
        g.add_node(skill)
        for prereq in prereqs:
            g.add_node(prereq)
            g.add_edge(prereq, skill)
    return g


def _find_all_prerequisites(
    graph: nx.DiGraph, skill: str
) -> list[str]:
    """Return all ancestor prerequisites for a skill in topological order."""
    if skill not in graph:
        return []
    ancestors = nx.ancestors(graph, skill)
    subgraph = graph.subgraph(ancestors | {skill})
    try:
        return list(nx.topological_sort(subgraph))
    except nx.NetworkXUnfeasible:
        return list(ancestors) + [skill]


def _match_course(
    skill_name: str,
    proficiency: str,
    catalog: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Find the best matching course for a skill and proficiency level.

    Prefers exact skill + proficiency match, then same skill different level,
    then partial name match.
    """
    skill_lower = skill_name.lower().strip()
    prof_lower = proficiency.lower().strip()

    exact_matches = [
        c for c in catalog
        if c["skill_name"].lower().strip() == skill_lower
        and c["proficiency_level"].lower().strip() == prof_lower
    ]
    if exact_matches:
        return exact_matches[0]

    skill_matches = [
        c for c in catalog
        if c["skill_name"].lower().strip() == skill_lower
    ]
    if skill_matches:
        return skill_matches[0]

    partial_matches = [
        c for c in catalog
        if skill_lower in c["skill_name"].lower() or c["skill_name"].lower() in skill_lower
    ]
    if partial_matches:
        return partial_matches[0]

    return None


async def generate_learning_path(
    gaps: list[dict[str, Any]],
    candidate_skills: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Generate an adaptive, topologically-sorted learning path.

    Algorithm:
    1. Build nx.DiGraph from skill_graph.json.
    2. For each gap skill, find all prerequisites via nx.ancestors().
    3. Expand gap list with missing prerequisites.
    4. Run topological sort on the subgraph.
    5. For each skill, select a grounded course from the catalog.
    6. Calculate cumulative hours and set dependency links.

    Args:
        gaps: Prioritized skill gaps from gap analysis.
        candidate_skills: Current candidate skills (to skip known ones).

    Returns:
        Ordered list of learning module dicts.
    """
    skill_graph = load_skill_graph()
    catalog = load_course_catalog()
    graph = _build_digraph(skill_graph)

    candidate_skill_names = {
        s["name"].lower().strip() for s in candidate_skills
    }

    all_needed_skills: set[str] = set()
    for gap in gaps:
        skill_name = gap["skill_name"]
        all_needed_skills.add(skill_name)

        prereqs = _find_all_prerequisites(graph, skill_name)
        for prereq in prereqs:
            if prereq.lower().strip() not in candidate_skill_names:
                all_needed_skills.add(prereq)

    subgraph_nodes = {s for s in all_needed_skills if s in graph}
    remaining = all_needed_skills - subgraph_nodes

    if subgraph_nodes:
        sub = graph.subgraph(subgraph_nodes).copy()
        try:
            sorted_skills = list(nx.topological_sort(sub))
        except nx.NetworkXUnfeasible:
            sorted_skills = list(subgraph_nodes)
    else:
        sorted_skills = []

    sorted_skills.extend(sorted(remaining))

    gap_map = {g["skill_name"].lower().strip(): g for g in gaps}
    modules: list[dict[str, Any]] = []
    skill_to_module_id: dict[str, str] = {}
    cumulative_hours = 0.0

    for order, skill_name in enumerate(sorted_skills, start=1):
        module_id = str(uuid.uuid4())
        skill_to_module_id[skill_name] = module_id

        gap_info = gap_map.get(skill_name.lower().strip(), {})
        gap_severity = gap_info.get("gap_severity", 0.5)
        gap_type = gap_info.get("gap_type", "missing")
        required_prof = gap_info.get("required_proficiency", "intermediate")
        onet_code = gap_info.get("onet_code", "")

        course = _match_course(skill_name, required_prof, catalog)

        prereq_ids = []
        if skill_name in graph:
            for pred in graph.predecessors(skill_name):
                if pred in skill_to_module_id:
                    prereq_ids.append(skill_to_module_id[pred])

        if course:
            course_info = {
                "course_id": course["course_id"],
                "title": course["title"],
                "provider": course["provider"],
                "url": course["url"],
                "estimated_hours": course["estimated_hours"],
                "difficulty": course.get("difficulty", required_prof),
                "format": course.get("format", "video"),
            }
            cumulative_hours += course["estimated_hours"]
        else:
            yt_course = await search_youtube_course(skill_name, required_prof)
            if yt_course:
                course_info = yt_course
                cumulative_hours += yt_course["estimated_hours"]
            else:
                course_info = {
                    "course_id": f"gen-{uuid.uuid4().hex[:8]}",
                    "title": f"Learn {skill_name}",
                    "provider": "Self-study",
                    "url": "",
                    "estimated_hours": 8.0,
                    "difficulty": required_prof,
                    "format": "self-paced",
                }
                cumulative_hours += 8.0

        modules.append({
            "module_id": module_id,
            "order": order,
            "skill_name": skill_name,
            "gap_severity": gap_severity,
            "gap_type": gap_type,
            "course": course_info,
            "prerequisite_module_ids": prereq_ids,
            "reasoning_trace": "",
            "onet_skill_code": onet_code,
        })

    logger.info(
        f"Generated path: {len(modules)} modules, {cumulative_hours:.1f} total hours"
    )
    return modules
