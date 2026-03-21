"""Custom exception hierarchy for the adaptive onboarding engine."""


class OnboardingBaseError(Exception):
    """Base exception for all application errors."""

    def __init__(self, message: str, detail: str | None = None) -> None:
        self.message = message
        self.detail = detail
        super().__init__(self.message)


class DocumentParsingError(OnboardingBaseError):
    """Raised when a document cannot be parsed (corrupt PDF, unsupported format)."""
    pass


class SkillExtractionError(OnboardingBaseError):
    """Raised when the LLM fails to extract skills from text."""
    pass


class LLMProviderError(OnboardingBaseError):
    """Raised when the configured LLM provider fails to respond."""
    pass


class GroqRateLimitError(LLMProviderError):
    """Raised when Groq returns a 429 rate-limit response."""
    pass


class EmbeddingError(OnboardingBaseError):
    """Raised when embedding generation fails."""
    pass


class VectorStoreError(OnboardingBaseError):
    """Raised when vector store operations fail."""
    pass


class StorageError(OnboardingBaseError):
    """Raised when file storage operations fail."""
    pass


class CacheError(OnboardingBaseError):
    """Raised when application caching operations fail."""
    pass


class GroundingError(OnboardingBaseError):
    """Raised when hallucination guard detects invented courses after max retries."""
    pass


class GapAnalysisError(OnboardingBaseError):
    """Raised when skill gap analysis produces invalid results."""
    pass


class PathGenerationError(OnboardingBaseError):
    """Raised when the learning path generator fails."""
    pass


class SessionNotFoundError(OnboardingBaseError):
    """Raised when a requested session_id does not exist."""
    pass


class FileValidationError(OnboardingBaseError):
    """Raised when an uploaded file fails validation (type, size)."""
    pass


class SessionError(OnboardingBaseError):
    """Raised when session storage (database) operations fail."""
    pass


class ConfigurationError(OnboardingBaseError):
    """Raised when required configuration values are missing or invalid."""
    pass
