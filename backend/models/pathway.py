"""Pydantic models for learning modules and adaptive learning paths."""

from pydantic import BaseModel, Field


class CourseInfo(BaseModel):
    """A grounded course from the course catalog."""
    course_id: str = Field(description="Unique course identifier from catalog")
    title: str = Field(description="Course title")
    provider: str = Field(description="Course provider (e.g. Coursera, Udemy)")
    url: str = Field(description="Direct link to course")
    estimated_hours: float = Field(description="Expected completion hours")
    difficulty: str = Field(description="beginner / intermediate / advanced")
    format: str = Field(description="Delivery format (video, article, hands-on, etc.)")


class LearningModule(BaseModel):
    """A single step in the adaptive learning path."""
    module_id: str = Field(description="UUID for this module")
    order: int = Field(description="Sequence position in the path")
    skill_name: str = Field(description="Skill this module teaches")
    gap_severity: float = Field(
        ge=0.0, le=1.0, description="How critical this gap is"
    )
    gap_type: str = Field(description="missing | needs_upgrade | adjacent")
    course: CourseInfo = Field(description="Grounded course assignment")
    prerequisite_module_ids: list[str] = Field(
        default_factory=list,
        description="Module IDs that must be completed first",
    )
    reasoning_trace: str = Field(
        default="", description="LLM-generated justification for this module"
    )
    onet_skill_code: str = Field(
        default="", description="O*NET code for the target skill"
    )


class AnalysisSummary(BaseModel):
    """High-level summary statistics of the gap analysis."""
    total_skills_found: int = Field(description="Skills identified in resume")
    skills_matched: int = Field(description="Skills already meeting requirements")
    skills_gap: int = Field(description="Number of identified gaps")
    estimated_total_hours: float = Field(
        description="Sum of estimated hours across all modules"
    )
    competency_coverage_percent: float = Field(
        description="Percentage of role requirements covered after path completion"
    )
    redundant_training_eliminated_percent: float = Field(
        description="Percentage of training avoided because candidate already has skill"
    )


class PipelineMetadata(BaseModel):
    """Observability metadata from the pipeline run."""
    groq_tokens_used: int = Field(default=0, description="Total Groq tokens consumed")
    bedrock_tokens_used: int = Field(
        default=0, description="Total Bedrock tokens consumed"
    )
    processing_time_ms: int = Field(default=0, description="End-to-end latency in ms")
    langsmith_trace_url: str = Field(
        default="", description="Link to LangSmith trace for this run"
    )


class LearningPath(BaseModel):
    """The complete adaptive learning path response."""
    session_id: str = Field(description="Unique session identifier")
    candidate_name: str = Field(description="Name of the candidate")
    target_role: str = Field(description="Target job title")
    analysis_summary: AnalysisSummary = Field(description="Gap analysis summary")
    learning_path: list[LearningModule] = Field(
        description="Ordered list of learning modules"
    )
    reasoning_summary: str = Field(
        default="",
        description="Overall narrative explaining the path recommendations",
    )
    pipeline_metadata: PipelineMetadata = Field(
        default_factory=PipelineMetadata,
        description="Pipeline observability data",
    )
