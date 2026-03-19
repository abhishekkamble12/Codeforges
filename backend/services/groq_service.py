"""Groq LLM client with retry logic and automatic Bedrock failover."""

import asyncio
import time
from typing import Any

from groq import AsyncGroq, RateLimitError, APIError

from core.config import get_settings
from core.logging import get_logger
from core.exceptions import GroqRateLimitError, LLMProviderError

logger = get_logger("groq_service")

_client: AsyncGroq | None = None


def get_groq_client() -> AsyncGroq:
    """Return a singleton async Groq client."""
    global _client
    if _client is None:
        settings = get_settings()
        _client = AsyncGroq(api_key=settings.GROQ_API_KEY)
    return _client


async def call_groq(
    messages: list[dict[str, str]],
    temperature: float | None = None,
    max_tokens: int | None = None,
    response_format: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Call Groq LLM with exponential-backoff retries.

    Args:
        messages: Chat messages in OpenAI format.
        temperature: Sampling temperature override.
        max_tokens: Max output tokens override.
        response_format: Optional response format spec.

    Returns:
        Dict with 'content' (str) and 'usage' (token counts).

    Raises:
        GroqRateLimitError: After exhausting retries on rate limit.
        LLMProviderError: On non-rate-limit API failures after retries.
    """
    settings = get_settings()
    client = get_groq_client()
    temp = temperature if temperature is not None else settings.GROQ_EXTRACTION_TEMPERATURE
    tokens = max_tokens or settings.LLM_MAX_TOKENS
    backoff_delays = [1, 2, 4]

    last_error: Exception | None = None

    for attempt, delay in enumerate(backoff_delays, start=1):
        try:
            start_ts = time.monotonic()
            kwargs: dict[str, Any] = {
                "model": settings.GROQ_MODEL,
                "messages": messages,
                "temperature": temp,
                "max_tokens": tokens,
            }
            if response_format:
                kwargs["response_format"] = response_format

            response = await client.chat.completions.create(**kwargs)
            elapsed = int((time.monotonic() - start_ts) * 1000)

            content = response.choices[0].message.content or ""
            usage = {
                "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                "total_tokens": response.usage.total_tokens if response.usage else 0,
            }

            logger.info(
                "Groq call succeeded",
                extra={
                    "extra_data": {
                        "attempt": attempt,
                        "elapsed_ms": elapsed,
                        "tokens": usage["total_tokens"],
                    }
                },
            )
            return {"content": content, "usage": usage}

        except RateLimitError as exc:
            last_error = exc
            logger.warning(
                f"Groq rate limit hit (attempt {attempt}/{len(backoff_delays)}), "
                f"retrying in {delay}s"
            )
            await asyncio.sleep(delay)

        except APIError as exc:
            last_error = exc
            logger.warning(
                f"Groq API error (attempt {attempt}/{len(backoff_delays)}): {exc}"
            )
            await asyncio.sleep(delay)

    if isinstance(last_error, RateLimitError):
        raise GroqRateLimitError(
            message="Groq rate limit exhausted after retries",
            detail=str(last_error),
        )
    raise LLMProviderError(
        message="Groq API failed after retries",
        detail=str(last_error),
    )


async def call_groq_with_fallback(
    messages: list[dict[str, str]],
    temperature: float | None = None,
    max_tokens: int | None = None,
    response_format: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Try Groq first; on failure, transparently fall back to Bedrock Claude.

    Returns:
        Dict with 'content', 'usage', and 'provider' ("groq" or "bedrock").
    """
    try:
        result = await call_groq(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format=response_format,
        )
        result["provider"] = "groq"
        return result

    except (GroqRateLimitError, LLMProviderError) as exc:
        logger.warning(f"Falling back to Bedrock Claude: {exc.message}")
        from services.bedrock_service import call_bedrock_llm

        result = await call_bedrock_llm(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        result["provider"] = "bedrock"
        return result
