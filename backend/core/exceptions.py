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
    """Raised when both Groq and Bedrock fail to respond."""
    pass


class GroqRateLimitError(LLMProviderError):
    """Raised when Groq returns a 429 rate-limit response."""
    pass


class BedrockThrottlingError(LLMProviderError):
    """Raised when AWS Bedrock returns a ThrottlingException."""
    pass


class EmbeddingError(OnboardingBaseError):
    """Raised when embedding generation fails."""
    pass


class VectorStoreError(OnboardingBaseError):
    """Raised when Qdrant operations fail."""
    pass


class StorageError(OnboardingBaseError):
    """Raised when S3 operations fail."""
    pass


class CacheError(OnboardingBaseError):
    """Raised when Redis operations fail (non-fatal, logged as warning)."""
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
