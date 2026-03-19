"""AWS Bedrock client for Claude LLM fallback and Titan embeddings."""

import asyncio
import json
import time
from typing import Any
from functools import lru_cache

import boto3
from botocore.exceptions import ClientError

from core.config import get_settings
from core.logging import get_logger
from core.exceptions import BedrockThrottlingError, LLMProviderError, EmbeddingError

logger = get_logger("bedrock_service")


@lru_cache()
def _get_bedrock_client() -> Any:
    """Return a cached bedrock-runtime boto3 client."""
    settings = get_settings()
    return boto3.client(
        "bedrock-runtime",
        region_name=settings.AWS_REGION,
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
    )


async def call_bedrock_llm(
    messages: list[dict[str, str]],
    temperature: float | None = None,
    max_tokens: int | None = None,
) -> dict[str, Any]:
    """Invoke Bedrock Claude Sonnet as LLM fallback.

    Args:
        messages: Chat messages in OpenAI-style format.
        temperature: Sampling temperature.
        max_tokens: Max tokens to generate.

    Returns:
        Dict with 'content' and 'usage'.

    Raises:
        BedrockThrottlingError: If Bedrock throttles the request.
        LLMProviderError: On other Bedrock failures.
    """
    settings = get_settings()
    temp = temperature if temperature is not None else settings.GROQ_EXTRACTION_TEMPERATURE
    tokens = max_tokens or settings.LLM_MAX_TOKENS
    client = _get_bedrock_client()

    system_msg = ""
    human_parts: list[str] = []
    for msg in messages:
        if msg["role"] == "system":
            system_msg = msg["content"]
        else:
            human_parts.append(msg["content"])

    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": tokens,
        "temperature": temp,
        "messages": [{"role": "user", "content": "\n".join(human_parts)}],
    }
    if system_msg:
        body["system"] = system_msg

    backoff_delays = [1, 2, 4]
    last_error: Exception | None = None

    for attempt, delay in enumerate(backoff_delays, start=1):
        try:
            start_ts = time.monotonic()
            response = await asyncio.to_thread(
                client.invoke_model,
                modelId=settings.BEDROCK_LLM_MODEL,
                contentType="application/json",
                accept="application/json",
                body=json.dumps(body),
            )
            elapsed = int((time.monotonic() - start_ts) * 1000)
            result = json.loads(response["body"].read())

            content = result.get("content", [{}])[0].get("text", "")
            usage_data = result.get("usage", {})

            logger.info(
                "Bedrock LLM call succeeded",
                extra={"extra_data": {"attempt": attempt, "elapsed_ms": elapsed}},
            )
            return {
                "content": content,
                "usage": {
                    "prompt_tokens": usage_data.get("input_tokens", 0),
                    "completion_tokens": usage_data.get("output_tokens", 0),
                    "total_tokens": usage_data.get("input_tokens", 0)
                    + usage_data.get("output_tokens", 0),
                },
            }
        except ClientError as exc:
            last_error = exc
            error_code = exc.response.get("Error", {}).get("Code", "")
            if error_code == "ThrottlingException":
                logger.warning(
                    f"Bedrock throttled (attempt {attempt}/{len(backoff_delays)})"
                )
                await asyncio.sleep(delay)
            else:
                raise LLMProviderError(
                    message=f"Bedrock error: {error_code}",
                    detail=str(exc),
                )

    raise BedrockThrottlingError(
        message="Bedrock throttled after retries", detail=str(last_error)
    )


async def get_embedding(text: str) -> list[float]:
    """Generate an embedding vector using SentenceTransformer.

    Falls back to Bedrock Titan if the local model is not available.

    Args:
        text: Input text to embed.

    Returns:
        List of floats representing the embedding vector.

    Raises:
        EmbeddingError: If embedding generation fails.
    """
    try:
        from services.embedding_service import embed_text
        return await embed_text(text)
    except Exception as exc:
        logger.warning(f"Local embedding failed, trying Bedrock Titan: {exc}")
        return await _get_titan_embedding(text)


async def _get_titan_embedding(text: str) -> list[float]:
    """Generate embedding via Bedrock Titan as fallback."""
    settings = get_settings()
    client = _get_bedrock_client()

    body = json.dumps({"inputText": text})
    try:
        response = await asyncio.to_thread(
            client.invoke_model,
            modelId=settings.BEDROCK_EMBED_MODEL,
            contentType="application/json",
            accept="application/json",
            body=body,
        )
        result = json.loads(response["body"].read())
        return result["embedding"]
    except Exception as exc:
        raise EmbeddingError(
            message="Bedrock Titan embedding failed", detail=str(exc)
        )


async def get_embeddings_batch(texts: list[str]) -> list[list[float]]:
    """Generate embeddings for a batch of texts.

    Args:
        texts: List of strings to embed.

    Returns:
        List of embedding vectors.
    """
    tasks = [get_embedding(t) for t in texts]
    return await asyncio.gather(*tasks)
