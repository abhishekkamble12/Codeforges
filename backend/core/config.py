"""Application configuration via Pydantic Settings with environment variable loading."""

from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache


class Settings(BaseSettings):
    """Central configuration loaded from environment variables."""

    # --- Groq ---
    GROQ_API_KEY: str = Field(default="", description="Groq cloud API key")
    GROQ_MODEL: str = Field(
        default="llama-3.1-70b-versatile",
        description="Primary Groq model identifier",
    )

    # --- AWS ---
    AWS_ACCESS_KEY_ID: str = Field(default="", description="AWS access key")
    AWS_SECRET_ACCESS_KEY: str = Field(default="", description="AWS secret key")
    AWS_REGION: str = Field(default="us-east-1", description="AWS region")
    S3_BUCKET_NAME: str = Field(
        default="adaptive-onboarding-docs", description="S3 bucket for document uploads"
    )
    BEDROCK_LLM_MODEL: str = Field(
        default="anthropic.claude-3-sonnet-20240229-v1:0",
        description="Bedrock LLM model ID for fallback",
    )
    BEDROCK_EMBED_MODEL: str = Field(
        default="amazon.titan-embed-text-v1",
        description="Bedrock embedding model ID",
    )

    # --- Qdrant ---
    QDRANT_URL: str = Field(
        default="http://localhost:6333", description="Qdrant server URL"
    )
    QDRANT_API_KEY: str = Field(
        default="", description="Qdrant API key (optional for local)"
    )

    # --- Redis ---
    REDIS_URL: str = Field(
        default="redis://localhost:6379", description="Redis connection URL"
    )

    # --- LangSmith ---
    LANGCHAIN_TRACING_V2: bool = Field(
        default=True, description="Enable LangSmith tracing"
    )
    LANGCHAIN_API_KEY: str = Field(default="", description="LangSmith API key")
    LANGCHAIN_PROJECT: str = Field(
        default="adaptive-onboarding", description="LangSmith project name"
    )

    # --- App ---
    APP_ENV: str = Field(default="development", description="Application environment")
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    MAX_FILE_SIZE_MB: int = Field(
        default=10, description="Maximum upload file size in MB"
    )

    # --- Derived constants ---
    GROQ_MAX_RETRIES: int = Field(default=3, description="Max retries for Groq API")
    GROQ_EXTRACTION_TEMPERATURE: float = Field(
        default=0.1, description="Temperature for deterministic extraction"
    )
    GROQ_REASONING_TEMPERATURE: float = Field(
        default=0.4, description="Temperature for reasoning traces"
    )
    LLM_MAX_TOKENS: int = Field(default=2000, description="Max tokens for LLM calls")
    EMBEDDING_DIMENSION: int = Field(
        default=384, description="SentenceTransformer embedding dimensions"
    )
    SKILL_SIMILARITY_THRESHOLD: float = Field(
        default=0.82, description="Cosine similarity threshold for skill normalization"
    )
    GAP_SIMILARITY_THRESHOLD: float = Field(
        default=0.88, description="Cosine similarity threshold for gap matching"
    )
    REDIS_TTL_SECONDS: int = Field(
        default=86400, description="Redis cache TTL (24 hours)"
    )
    MAX_HALLUCINATION_RETRIES: int = Field(
        default=2, description="Max path regeneration retries on grounding failure"
    )
    CHUNK_SIZE_TOKENS: int = Field(
        default=512, description="Text chunk size in tokens for embedding"
    )

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


@lru_cache()
def get_settings() -> Settings:
    """Return cached singleton Settings instance."""
    return Settings()
