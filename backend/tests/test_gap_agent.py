"""Tests for the skill gap analysis chain."""

import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chains.gap_chain import _proficiency_score


class TestProficiencyScoring:
    """Tests for proficiency level to numeric score conversion."""

    def test_beginner_score(self):
        assert _proficiency_score("beginner") == 0.25

    def test_intermediate_score(self):
        assert _proficiency_score("intermediate") == 0.50

    def test_advanced_score(self):
        assert _proficiency_score("advanced") == 0.75

    def test_expert_score(self):
        assert _proficiency_score("expert") == 1.0

    def test_unknown_level_returns_zero(self):
        assert _proficiency_score("master") == 0.0

    def test_case_insensitive(self):
        assert _proficiency_score("BEGINNER") == 0.25
        assert _proficiency_score("Intermediate") == 0.50


@pytest.mark.asyncio
async def test_gap_analysis_basic(sample_candidate_skills, sample_required_skills):
    """Gap analysis identifies missing and matched skills."""
    from chains.gap_chain import analyze_skill_gaps

    result = await analyze_skill_gaps(sample_candidate_skills, sample_required_skills)

    assert "gaps" in result
    assert "matched_count" in result
    assert "candidate_skills_count" in result
    assert result["candidate_skills_count"] == len(sample_candidate_skills)
    assert result["matched_count"] >= 0
    assert len(result["gaps"]) <= 15


@pytest.mark.asyncio
async def test_gap_severity_range(sample_candidate_skills, sample_required_skills):
    """All gap severities must be between 0.0 and 1.0."""
    from chains.gap_chain import analyze_skill_gaps

    result = await analyze_skill_gaps(sample_candidate_skills, sample_required_skills)

    for gap in result["gaps"]:
        assert 0.0 <= gap["gap_severity"] <= 1.0


@pytest.mark.asyncio
async def test_gap_types_valid(sample_candidate_skills, sample_required_skills):
    """All gap types must be one of the defined enum values."""
    from chains.gap_chain import analyze_skill_gaps

    result = await analyze_skill_gaps(sample_candidate_skills, sample_required_skills)
    valid_types = {"missing", "needs_upgrade", "adjacent"}

    for gap in result["gaps"]:
        assert gap["gap_type"] in valid_types


@pytest.mark.asyncio
async def test_gaps_sorted_by_severity(sample_candidate_skills, sample_required_skills):
    """Gaps should be sorted by severity in descending order."""
    from chains.gap_chain import analyze_skill_gaps

    result = await analyze_skill_gaps(sample_candidate_skills, sample_required_skills)
    severities = [g["gap_severity"] for g in result["gaps"]]

    for i in range(len(severities) - 1):
        assert severities[i] >= severities[i + 1]
