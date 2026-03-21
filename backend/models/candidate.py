"""Pydantic models for candidate profiles and session tracking."""

from datetime import datetime, timezone
from pydantic import BaseModel, Field


class CandidateProfile(BaseModel):
    """Profile assembled during the onboarding analysis."""
    session_id: str = Field(description="UUID linking all artifacts for this analysis")
    candidate_name: str = Field(description="Full name of the candidate")
    target_role: str = Field(description="Target job title")
    company: str = Field(default="", description="Target company name")
    resume_storage_path: str = Field(description="Storage object path for the uploaded resume")
    jd_storage_path: str = Field(description="Storage object path for the uploaded JD")
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp when the session was created",
    )


class SessionStatus(BaseModel):
    """Tracks the pipeline execution state for a session."""
    session_id: str = Field(description="UUID of the session")
    status: str = Field(
        default="pending",
        description="pending | processing | complete | failed",
    )
    error_message: str | None = Field(
        default=None, description="Error detail if status is failed"
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Session creation time",
    )
    completed_at: datetime | None = Field(
        default=None, description="Pipeline completion time"
    )
