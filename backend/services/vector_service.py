"""Vector store service using Supabase PostgreSQL + pgvector via asyncpg."""

from __future__ import annotations

import json
from typing import Any

import asyncpg

from core.config import get_settings
from core.exceptions import VectorStoreError

# ---------------------------------------------------------------------------
# Table name constants used for pgvector-backed similarity search
# ---------------------------------------------------------------------------

SKILLS_TAXONOMY_TABLE = "skills_taxonomy"
RESUME_CHUNKS_TABLE = "resume_chunks"
DOCUMENTS_TABLE = "documents"


# ---------------------------------------------------------------------------
# Connection helper
# ---------------------------------------------------------------------------


async def get_db_connection() -> asyncpg.Connection:
    """Open and return a new asyncpg connection using DATABASE_URL from settings."""
    settings = get_settings()
    try:
        conn = await asyncpg.connect(settings.DATABASE_URL)
        return conn
    except Exception as exc:
        raise VectorStoreError(
            "Failed to connect to the database", detail=str(exc)
        ) from exc


async def ensure_vector_schema() -> None:
    """Ensure pgvector extension and required tables exist."""
    conn = await get_db_connection()
    try:
        await conn.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        
        await conn.execute(f"""
            CREATE TABLE IF NOT EXISTS {RESUME_CHUNKS_TABLE} (
                id UUID PRIMARY KEY,
                session_id TEXT NOT NULL,
                content TEXT NOT NULL,
                embedding VECTOR(384),
                metadata JSONB
            );
        """)

        await conn.execute(f"""
            CREATE TABLE IF NOT EXISTS {SKILLS_TAXONOMY_TABLE} (
                id UUID PRIMARY KEY,
                skill_id TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                category TEXT,
                onet_code TEXT,
                description TEXT,
                embedding VECTOR(384)
            );
        """)

        await conn.execute(f"""
            CREATE TABLE IF NOT EXISTS {DOCUMENTS_TABLE} (
                id UUID PRIMARY KEY,
                content TEXT NOT NULL,
                metadata JSONB,
                embedding VECTOR(384)
            );
        """)
    except Exception as exc:
        raise VectorStoreError(
            "Failed to ensure vector schema", detail=str(exc)
        ) from exc
    finally:
        await conn.close()


# ---------------------------------------------------------------------------
# Upsert
# ---------------------------------------------------------------------------


async def upsert_embeddings(table: str, records: list[dict[str, Any]]) -> None:
    """Upsert a list of records into *table*.

    Each record is a dict whose keys match the table columns.
    Conflict resolution:
      - skills_taxonomy  → ON CONFLICT (skill_id) DO UPDATE
      - documents / resume_chunks → ON CONFLICT (id) DO UPDATE
    """
    if not records:
        return

    conn = await get_db_connection()
    try:
        if table == SKILLS_TAXONOMY_TABLE:
            await _upsert_skills_taxonomy(conn, records)
        elif table in (DOCUMENTS_TABLE, RESUME_CHUNKS_TABLE):
            await _upsert_by_id(conn, table, records)
        else:
            # Generic fallback: attempt upsert by id
            await _upsert_by_id(conn, table, records)
    except VectorStoreError:
        raise
    except Exception as exc:
        raise VectorStoreError(
            f"upsert_embeddings failed for table '{table}'", detail=str(exc)
        ) from exc
    finally:
        await conn.close()


async def _upsert_skills_taxonomy(
    conn: asyncpg.Connection, records: list[dict[str, Any]]
) -> None:
    sql = """
        INSERT INTO skills_taxonomy (id, skill_id, name, category, onet_code, description, embedding)
        VALUES ($1, $2, $3, $4, $5, $6, $7::vector)
        ON CONFLICT (skill_id) DO UPDATE SET
            name        = EXCLUDED.name,
            category    = EXCLUDED.category,
            onet_code   = EXCLUDED.onet_code,
            description = EXCLUDED.description,
            embedding   = EXCLUDED.embedding
    """
    rows = [
        (
            r.get("id"),
            r.get("skill_id"),
            r.get("name"),
            r.get("category"),
            r.get("onet_code"),
            r.get("description"),
            _vector_literal(r.get("embedding")),
        )
        for r in records
    ]
    await conn.executemany(sql, rows)


async def _upsert_by_id(
    conn: asyncpg.Connection, table: str, records: list[dict[str, Any]]
) -> None:
    """Generic upsert for tables with an `id` primary key."""
    if not records:
        return

    # Determine columns from the first record
    columns = list(records[0].keys())
    col_list = ", ".join(columns)
    placeholders = ", ".join(
        f"${i + 1}{'::vector' if col == 'embedding' else ''}"
        for i, col in enumerate(columns)
    )
    update_set = ", ".join(
        f"{col} = EXCLUDED.{col}" for col in columns if col != "id"
    )

    sql = (
        f"INSERT INTO {table} ({col_list}) VALUES ({placeholders}) "
        f"ON CONFLICT (id) DO UPDATE SET {update_set}"
    )

    rows = []
    for r in records:
        row = []
        for col in columns:
            val = r.get(col)
            if col == "embedding":
                val = _vector_literal(val)
            elif col == "metadata" and isinstance(val, dict):
                val = json.dumps(val)
            row.append(val)
        rows.append(tuple(row))

    await conn.executemany(sql, rows)


# ---------------------------------------------------------------------------
# Similarity search
# ---------------------------------------------------------------------------


async def search_similar(
    table: str,
    query_vector: list[float],
    limit: int = 10,
    score_threshold: float = 0.0,
    filter_conditions: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Return up to *limit* records ordered by descending cosine similarity.

    Each result dict has keys: ``id``, ``score``, ``payload``.
    Only results with score >= score_threshold are returned.
    """
    conn = await get_db_connection()
    try:
        vector_str = _vector_literal(query_vector)
        params: list[Any] = [vector_str]
        param_idx = 2  # $1 is the query vector

        where_clauses: list[str] = []

        if filter_conditions:
            for key, value in filter_conditions.items():
                if key == "session_id":
                    where_clauses.append(f"session_id = ${param_idx}")
                    params.append(value)
                else:
                    # metadata JSONB containment filter
                    where_clauses.append(f"metadata @> ${param_idx}::jsonb")
                    params.append(json.dumps({key: value}))
                param_idx += 1

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        sql = f"""
            SELECT id, content, metadata,
                   1 - (embedding <=> $1::vector) AS score
            FROM {table}
            {where_sql}
            ORDER BY embedding <=> $1::vector
            LIMIT ${param_idx}
        """
        params.append(limit)

        rows = await conn.fetch(sql, *params)

        results = []
        for row in rows:
            score = float(row["score"])
            if score < score_threshold:
                continue
            metadata = row["metadata"]
            if isinstance(metadata, str):
                metadata = json.loads(metadata)
            results.append(
                {
                    "id": str(row["id"]),
                    "score": score,
                    "payload": {
                        "content": row["content"],
                        "metadata": metadata or {},
                    },
                }
            )

        return results
    except VectorStoreError:
        raise
    except Exception as exc:
        raise VectorStoreError(
            f"search_similar failed for table '{table}'", detail=str(exc)
        ) from exc
    finally:
        await conn.close()


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------


async def delete_by_filter(table: str, field: str, value: Any) -> None:
    """Delete all rows in *table* where *field* = *value*."""
    conn = await get_db_connection()
    try:
        sql = f"DELETE FROM {table} WHERE {field} = $1"
        await conn.execute(sql, value)
    except Exception as exc:
        raise VectorStoreError(
            f"delete_by_filter failed for table '{table}'", detail=str(exc)
        ) from exc
    finally:
        await conn.close()


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _vector_literal(embedding: list[float] | None) -> str | None:
    """Convert a Python float list to a pgvector literal string, e.g. '[0.1,0.2,...]'."""
    if embedding is None:
        return None
    return "[" + ",".join(str(v) for v in embedding) + "]"
