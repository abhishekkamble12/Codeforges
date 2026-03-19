"""Pydantic models for skills, proficiency levels, and skill gap analysis."""

from enum import Enum
from pydantic import BaseModel, Field


class ProficiencyLevel(str, Enum):
    """Standardised proficiency tiers aligned with O*NET scale."""
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


PROFICIENCY_SCORE_MAP: dict[ProficiencyLevel, float] = {
    ProficiencyLevel.BEGINNER: 0.25,
    ProficiencyLevel.INTERMEDIATE: 0.50,
    ProficiencyLevel.ADVANCED: 0.75,
    ProficiencyLevel.EXPERT: 1.0,
}


class SkillCategory(str, Enum):
    """Broad skill categories."""
    TECHNICAL = "technical"
    SOFT = "soft"
    DOMAIN = "domain"
    TOOL = "tool"
    CERTIFICATION = "certification"


class GapType(str, Enum):
    """Classification of a skill gap."""
    MISSING = "missing"
    NEEDS_UPGRADE = "needs_upgrade"
    ADJACENT = "adjacent"


class Skill(BaseModel):
    """A single skill extracted from a document."""
    name: str = Field(description="Normalized skill name in title case")
    category: SkillCategory = Field(description="Broad category of the skill")
    proficiency: ProficiencyLevel = Field(description="Candidate proficiency level")
    evidence: str = Field(description="Exact quote from source proving this skill")
    years_experience: float | None = Field(
        default=None, description="Years of experience if mentioned"
    )
    onet_code: str | None = Field(
        default=None, description="Matched O*NET skill code"
    )


class SkillSet(BaseModel):
    """Collection of skills extracted from a single source."""
    skills: list[Skill] = Field(
        default_factory=list, description="List of extracted skills"
    )


class SkillGap(BaseModel):
    """A single identified gap between candidate and role requirements."""
    skill_name: str = Field(description="Name of the required skill")
    gap_type: GapType = Field(description="Whether skill is missing or needs upgrade")
    gap_severity: float = Field(
        ge=0.0, le=1.0,
        description="Severity score: role_weight * (1 - candidate_level_score)",
    )
    required_proficiency: ProficiencyLevel = Field(
        description="Proficiency the role demands"
    )
    current_proficiency: ProficiencyLevel | None = Field(
        default=None, description="Candidate's current level if any"
    )
    role_weight: float = Field(
        ge=0.0, le=1.0,
        description="How critical this skill is to the target role",
    )
    onet_code: str | None = Field(
        default=None, description="O*NET skill code"
    )


class GapAnalysis(BaseModel):
    """Complete gap analysis between candidate and role."""
    candidate_skills_count: int = Field(description="Total skills found in resume")
    required_skills_count: int = Field(description="Total skills required by JD")
    matched_count: int = Field(description="Skills that meet role requirements")
    gaps: list[SkillGap] = Field(description="Prioritised list of skill gaps")
