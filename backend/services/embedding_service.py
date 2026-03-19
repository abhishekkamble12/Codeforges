"""Local embedding service using HuggingFace SentenceTransformers."""

import asyncio
from functools import lru_cache
from typing import Any

from sentence_transformers import SentenceTransformer
import numpy as np

from core.config import get_settings
from core.logging import get_logger
from core.exceptions import EmbeddingError

logger = get_logger("embedding_service")

_model: SentenceTransformer | None = None
MODEL_NAME = "all-MiniLM-L6-v2"


def get_model() -> SentenceTransformer:
    """Return cached SentenceTransformer model."""
    global _model
    if _model is None:
        logger.info(f"Loading SentenceTransformer model: {MODEL_NAME}")
        _model = SentenceTransformer(MODEL_NAME)
    return _model


async def embed_text(text: str) -> list[float]:
    """Generate embedding for a single text string.

    Args:
        text: Input text to embed.

    Returns:
        384-dimensional embedding vector as list of floats.

    Raises:
        EmbeddingError: If embedding generation fails.
    """
    try:
        model = get_model()
        vector = await asyncio.to_thread(model.encode, text, normalize_embeddings=True)
        return vector.tolist()
    except Exception as exc:
        raise EmbeddingError(
            message="SentenceTransformer embedding failed", detail=str(exc)
        )


async def embed_texts(texts: list[str]) -> list[list[float]]:
    """Generate embeddings for a batch of texts.

    Args:
        texts: List of input texts.

    Returns:
        List of 384-dimensional embedding vectors.
    """
    try:
        model = get_model()
        vectors = await asyncio.to_thread(
            model.encode, texts, normalize_embeddings=True, batch_size=32
        )
        return [v.tolist() for v in vectors]
    except Exception as exc:
        raise EmbeddingError(
            message="Batch embedding failed", detail=str(exc)
        )


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Compute cosine similarity between two vectors.

    Args:
        vec_a: First embedding vector.
        vec_b: Second embedding vector.

    Returns:
        Cosine similarity score between -1 and 1.
    """
    a = np.array(vec_a)
    b = np.array(vec_b)
    dot = np.dot(a, b)
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(dot / (norm_a * norm_b))
