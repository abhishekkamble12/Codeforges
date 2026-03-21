"""API request and response schemas for all endpoints."""

from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    """Response after uploading resume and JD files."""
    session_id: str = Field(description="Unique session identifier")
    resume_storage_path: str = Field(description="Storage path where resume was stored")
    jd_storage_path: str = Field(description="Storage path where JD was stored")
    resume_signed_url: str | None = Field(default=None, description="Signed URL for the resume file (if available)")
    jd_signed_url: str | None = Field(default=None, description="Signed URL for the job description file (if available)")
    status: str = Field(default="uploaded", description="Upload status")


class AnalyzeRequest(BaseModel):
    """Request body to trigger the analysis pipeline."""
    session_id: str = Field(description="Session ID from the upload step")
    candidate_name: str = Field(description="Candidate's full name")
    target_role: str = Field(description="Target job title")
    company: str = Field(default="", description="Target company name")


class AnalyzeResponse(BaseModel):
    """Immediate response confirming pipeline was queued."""
    task_id: str = Field(description="Async task identifier (same as session_id)")
    status: str = Field(default="processing", description="Current pipeline status")
    message: str = Field(
        default="Analysis pipeline started. Poll GET /api/v1/pathway/{session_id} for results.",
        description="Human-readable status message",
    )


class PathwayStatusResponse(BaseModel):
    """Polling-friendly response when pathway is not yet ready."""
    session_id: str = Field(description="Session identifier")
    status: str = Field(description="processing | complete | failed")
    message: str = Field(default="", description="Status message or error detail")


class HealthCheckResponse(BaseModel):
    """Health endpoint response with component latencies."""
    status: str = Field(description="overall health: healthy | degraded | unhealthy")
    version: str = Field(default="1.0.0", description="Application version")
    components: dict[str, dict] = Field(
        default_factory=dict,
        description="Per-component health status and latency_ms",
    )
