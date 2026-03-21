"""Application configuration via Pydantic Settings with environment variable loading."""

from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache


class Settings(BaseSettings):
    """Central configuration loaded from environment variables."""

    # --- Supabase ---
    SUPABASE_URL: str = Field(default="", description="Supabase project URL, e.g. https://xxxx.supabase.co")
    SUPABASE_ANON_KEY: str = Field(default="", description="Supabase anonymous/public key")
    SUPABASE_SERVICE_ROLE_KEY: str = Field(default="", description="Supabase service role key")
    DATABASE_URL: str = Field(default="", description="PostgreSQL connection string for asyncpg")

    # --- Groq & APIs ---
    # Private API key is read from `app_secrets` if not provided here.
    GROQ_API_KEY: str = Field(default="", description="Groq cloud API key (optional; prefer app_secrets)")
    GROQ_MODEL: str = Field(default="llama-3.3-70b-versatile", description="Primary Groq model identifier")
    TAVILY_API_KEY: str = Field(default="", description="Tavily Search API key")
    YOUTUBE_API_KEY: str = Field(default="", description="YouTube Data API v3 key")

    # --- App ---
    APP_ENV: str = Field(default="development", description="Application environment")
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    MAX_FILE_SIZE_MB: int = Field(default=10, description="Maximum upload file size in MB")

    # --- Tuning ---
    GROQ_MAX_RETRIES: int = Field(default=3, description="Max retries for Groq API")
    GROQ_EXTRACTION_TEMPERATURE: float = Field(default=0.1, description="Temperature for deterministic extraction")
    GROQ_REASONING_TEMPERATURE: float = Field(default=0.4, description="Temperature for reasoning traces")
    LLM_MAX_TOKENS: int = Field(default=2000, description="Max tokens for LLM calls")
    EMBEDDING_DIMENSION: int = Field(default=384, description="SentenceTransformer embedding dimensions")
    SKILL_SIMILARITY_THRESHOLD: float = Field(default=0.82, description="Cosine similarity threshold for skill normalization")
    GAP_SIMILARITY_THRESHOLD: float = Field(default=0.88, description="Cosine similarity threshold for gap matching")
    MAX_HALLUCINATION_RETRIES: int = Field(default=2, description="Max path regeneration retries on grounding failure")
    CHUNK_SIZE_TOKENS: int = Field(default=512, description="Text chunk size in tokens for embedding")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


@lru_cache()
def get_settings() -> Settings:
    """Return cached singleton Settings instance."""
    return Settings()
