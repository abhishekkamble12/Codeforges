"""Tests for the adaptive path generation chain."""

import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chains.path_chain import (
    load_skill_graph,
    load_course_catalog,
    _build_digraph,
    _find_all_prerequisites,
    _match_course,
)


class TestSkillGraph:
    """Tests for skill graph loading and DAG operations."""

    def test_load_skill_graph(self):
        """Skill graph loads with 100+ nodes."""
        graph = load_skill_graph()
        assert isinstance(graph, dict)
        assert len(graph) >= 100

    def test_build_digraph(self):
        """NetworkX graph is built correctly from adjacency list."""
        graph = load_skill_graph()
        g = _build_digraph(graph)
        assert g.number_of_nodes() > 100

    def test_topological_sort_valid(self):
        """The graph must be a valid DAG (no cycles)."""
        import networkx as nx
        graph = load_skill_graph()
        g = _build_digraph(graph)
        assert nx.is_directed_acyclic_graph(g)

    def test_find_prerequisites_kubernetes(self):
        """Kubernetes prerequisites include Docker and Linux Basics."""
        graph = load_skill_graph()
        g = _build_digraph(graph)
        prereqs = _find_all_prerequisites(g, "Kubernetes")
        prereq_names = {p for p in prereqs}
        assert "Docker" in prereq_names
        assert "Linux Basics" in prereq_names

    def test_find_prerequisites_unknown_skill(self):
        """Unknown skills return empty prerequisites."""
        graph = load_skill_graph()
        g = _build_digraph(graph)
        prereqs = _find_all_prerequisites(g, "NonExistentSkill999")
        assert prereqs == []


class TestCourseCatalog:
    """Tests for course catalog loading and matching."""

    def test_load_catalog(self):
        """Catalog loads with 60+ entries."""
        catalog = load_course_catalog()
        assert isinstance(catalog, list)
        assert len(catalog) >= 60

    def test_unique_course_ids(self):
        """All course_ids in the catalog must be unique."""
        catalog = load_course_catalog()
        ids = [c["course_id"] for c in catalog]
        assert len(ids) == len(set(ids))

    def test_match_course_exact(self):
        """Exact skill+proficiency match returns a course."""
        catalog = load_course_catalog()
        course = _match_course("Python", "intermediate", catalog)
        assert course is not None
        assert course["skill_name"] == "Python"

    def test_match_course_fallback(self):
        """Skill-only match (different proficiency) still returns a course."""
        catalog = load_course_catalog()
        course = _match_course("Python", "expert", catalog)
        assert course is not None

    def test_match_nonexistent_returns_none(self):
        """Completely unknown skill returns None."""
        catalog = load_course_catalog()
        course = _match_course("QuantumBioinformatics", "advanced", catalog)
        assert course is None


@pytest.mark.asyncio
async def test_generate_learning_path():
    """Path generation produces ordered modules with valid structure."""
    from chains.path_chain import generate_learning_path

    gaps = [
        {"skill_name": "Docker", "gap_type": "missing", "gap_severity": 0.8, "required_proficiency": "intermediate", "onet_code": ""},
        {"skill_name": "Kubernetes", "gap_type": "missing", "gap_severity": 0.7, "required_proficiency": "advanced", "onet_code": ""},
    ]
    candidate_skills = [
        {"name": "Python", "proficiency": "advanced"},
        {"name": "Linux Basics", "proficiency": "intermediate"},
    ]

    modules = await generate_learning_path(gaps, candidate_skills)

    assert len(modules) >= 2
    for mod in modules:
        assert "module_id" in mod
        assert "order" in mod
        assert "skill_name" in mod
        assert "course" in mod
        assert "prerequisite_module_ids" in mod

    orders = [m["order"] for m in modules]
    assert orders == sorted(orders)
