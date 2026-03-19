"""LangGraph state definition carrying all intermediate results across pipeline nodes."""

from typing import TypedDict, Any


class OnboardingState(TypedDict, total=False):
    """Typed state object passed through every LangGraph node.

    All intermediate results accumulate here so downstream nodes
    can access outputs from any upstream node.
    """

    # --- Session identifiers ---
    session_id: str
    candidate_name: str
    target_role: str
    company: str

    # --- S3 keys ---
    resume_s3_key: str
    jd_s3_key: str

    # --- Document parsing outputs ---
    raw_text_resume: str
    raw_text_jd: str
    resume_chunks: list[str]
    jd_chunks: list[str]

    # --- Skill extraction outputs ---
    candidate_skills: list[dict[str, Any]]
    required_skills: list[dict[str, Any]]
    preferred_skills: list[dict[str, Any]]

    # --- Embedding indexer ---
    skills_indexed: bool

    # --- Gap analysis ---
    gap_analysis: dict[str, Any]
    gaps: list[dict[str, Any]]
    matched_count: int

    # --- Prerequisite mapping ---
    expanded_gaps: list[dict[str, Any]]

    # --- Path generation ---
    learning_modules: list[dict[str, Any]]

    # --- Reasoning traces ---
    reasoning_summary: str

    # --- Validation ---
    needs_regeneration: bool
    regeneration_count: int
    validation_errors: list[str]

    # --- Final response ---
    learning_path_response: dict[str, Any]

    # --- Observability ---
    groq_tokens_used: int
    bedrock_tokens_used: int
    processing_start_ms: int
    errors: list[str]
