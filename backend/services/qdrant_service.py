"""Qdrant vector store operations: collection management, upsert, and search."""

import asyncio
from typing import Any
from functools import lru_cache

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)

from core.config import get_settings
from core.logging import get_logger
from core.exceptions import VectorStoreError

logger = get_logger("qdrant_service")

SKILLS_TAXONOMY_COLLECTION = "skills_taxonomy"
RESUME_CHUNKS_COLLECTION = "resume_chunks"
LEARNING_PATHS_COLLECTION = "learning_paths"

_client: QdrantClient | None = None


def get_qdrant_client() -> QdrantClient:
    """Return singleton Qdrant client."""
    global _client
    if _client is None:
        settings = get_settings()
        kwargs: dict[str, Any] = {"url": settings.QDRANT_URL}
        if settings.QDRANT_API_KEY:
            kwargs["api_key"] = settings.QDRANT_API_KEY
        _client = QdrantClient(**kwargs)
    return _client


async def ensure_collection(
    name: str, vector_size: int | None = None
) -> None:
    """Create a collection if it does not exist.

    Args:
        name: Collection name.
        vector_size: Embedding dimension (defaults to config value).
    """
    settings = get_settings()
    size = vector_size or settings.EMBEDDING_DIMENSION
    client = get_qdrant_client()
    try:
        collections = await asyncio.to_thread(client.get_collections)
        existing = {c.name for c in collections.collections}
        if name not in existing:
            await asyncio.to_thread(
                client.create_collection,
                collection_name=name,
                vectors_config=VectorParams(size=size, distance=Distance.COSINE),
            )
            logger.info(f"Created Qdrant collection: {name} (dim={size})")
        else:
            logger.info(f"Qdrant collection already exists: {name}")
    except Exception as exc:
        raise VectorStoreError(
            message=f"Failed to ensure collection {name}", detail=str(exc)
        )


async def upsert_points(
    collection: str,
    points: list[dict[str, Any]],
) -> None:
    """Upsert a batch of points into a Qdrant collection.

    Args:
        collection: Target collection name.
        points: List of dicts with 'id', 'vector', and 'payload'.
    """
    client = get_qdrant_client()
    try:
        structs = [
            PointStruct(id=p["id"], vector=p["vector"], payload=p.get("payload", {}))
            for p in points
        ]
        await asyncio.to_thread(
            client.upsert, collection_name=collection, points=structs
        )
        logger.info(f"Upserted {len(structs)} points to {collection}")
    except Exception as exc:
        raise VectorStoreError(
            message=f"Upsert failed for {collection}", detail=str(exc)
        )


async def search_similar(
    collection: str,
    query_vector: list[float],
    limit: int = 10,
    score_threshold: float = 0.0,
    filter_conditions: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Search for similar vectors in a collection.

    Args:
        collection: Collection to search.
        query_vector: Query embedding.
        limit: Maximum results to return.
        score_threshold: Minimum cosine similarity.
        filter_conditions: Optional payload filter as {field: value}.

    Returns:
        List of dicts with 'id', 'score', and 'payload'.
    """
    client = get_qdrant_client()
    try:
        query_filter = None
        if filter_conditions:
            must_conditions = [
                FieldCondition(key=k, match=MatchValue(value=v))
                for k, v in filter_conditions.items()
            ]
            query_filter = Filter(must=must_conditions)

        results = await asyncio.to_thread(
            client.search,
            collection_name=collection,
            query_vector=query_vector,
            limit=limit,
            score_threshold=score_threshold,
            query_filter=query_filter,
        )
        return [
            {"id": r.id, "score": r.score, "payload": r.payload} for r in results
        ]
    except Exception as exc:
        raise VectorStoreError(
            message=f"Search failed in {collection}", detail=str(exc)
        )


async def delete_by_filter(
    collection: str, field: str, value: Any
) -> None:
    """Delete points matching a payload filter.

    Args:
        collection: Target collection.
        field: Payload field name.
        value: Value to match for deletion.
    """
    client = get_qdrant_client()
    try:
        await asyncio.to_thread(
            client.delete,
            collection_name=collection,
            points_selector=Filter(
                must=[FieldCondition(key=field, match=MatchValue(value=value))]
            ),
        )
        logger.info(f"Deleted points from {collection} where {field}={value}")
    except Exception as exc:
        raise VectorStoreError(
            message=f"Delete failed in {collection}", detail=str(exc)
        )


async def init_collections() -> None:
    """Create all required Qdrant collections at startup."""
    settings = get_settings()
    dim = settings.EMBEDDING_DIMENSION
    await ensure_collection(SKILLS_TAXONOMY_COLLECTION, dim)
    await ensure_collection(RESUME_CHUNKS_COLLECTION, dim)
    await ensure_collection(LEARNING_PATHS_COLLECTION, dim)
