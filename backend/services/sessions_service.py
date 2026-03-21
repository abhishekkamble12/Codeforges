"""Supabase/PostgreSQL-backed session state.

This replaces the previous cache-based session storage and ensures the
pipeline status and results survive across process restarts.
"""

from __future__ import annotations

import json
from typing import Any

import asyncpg

from core.config import get_settings
from core.exceptions import SessionError


SESSIONS_TABLE = "sessions"


async def _get_conn() -> asyncpg.Connection:
    settings = get_settings()
    try:
        return await asyncpg.connect(settings.DATABASE_URL)
    except Exception as exc:
        raise SessionError(
            message="Failed to connect to database for sessions",
            detail=str(exc),
        ) from exc


async def ensure_sessions_schema() -> None:
    """Create required DB tables if they don't exist yet."""
    conn = await _get_conn()
    try:
        await conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {SESSIONS_TABLE} (
                session_id           text PRIMARY KEY,
                status               text NOT NULL,
                resume_storage_path text NOT NULL,
                jd_storage_path     text NOT NULL,
                candidate_name      text,
                target_role         text,
                company             text,
                result              jsonb,
                error               text,
                created_at          timestamptz NOT NULL DEFAULT now(),
                updated_at          timestamptz NOT NULL DEFAULT now()
            );

            CREATE INDEX IF NOT EXISTS {SESSIONS_TABLE}_status_idx
                ON {SESSIONS_TABLE} (status);

            CREATE INDEX IF NOT EXISTS {SESSIONS_TABLE}_updated_at_idx
                ON {SESSIONS_TABLE} (updated_at);
            """
        )
    except Exception as exc:
        raise SessionError(
            message="Failed to ensure sessions schema",
            detail=str(exc),
        ) from exc
    finally:
        await conn.close()


async def create_uploaded_session(
    session_id: str,
    resume_storage_path: str,
    jd_storage_path: str,
) -> None:
    """Create/overwrite an 'uploaded' session row."""
    conn = await _get_conn()
    try:
        await conn.execute(
            f"""
            INSERT INTO {SESSIONS_TABLE} (
                session_id, status, resume_storage_path, jd_storage_path
            ) VALUES ($1, 'uploaded', $2, $3)
            ON CONFLICT (session_id) DO UPDATE SET
                status = 'uploaded',
                resume_storage_path = EXCLUDED.resume_storage_path,
                jd_storage_path = EXCLUDED.jd_storage_path,
                result = NULL,
                error = NULL,
                updated_at = now()
            """,
            session_id,
            resume_storage_path,
            jd_storage_path,
        )
    except Exception as exc:
        raise SessionError(
            message="Failed to create uploaded session",
            detail=str(exc),
        ) from exc
    finally:
        await conn.close()


async def set_session_status(
    session_id: str,
    *,
    status: str,
    candidate_name: str | None = None,
    target_role: str | None = None,
    company: str | None = None,
    result: dict[str, Any] | None = None,
    error: str | None = None,
) -> None:
    """Update status and optional metadata/result for a session."""
    conn = await _get_conn()
    try:
        payload = json.dumps(result) if result is not None else None
        await conn.execute(
            f"""
            UPDATE {SESSIONS_TABLE}
            SET
                status = $2,
                candidate_name = COALESCE($3, candidate_name),
                target_role = COALESCE($4, target_role),
                company = COALESCE($5, company),
                result = COALESCE($6::jsonb, result),
                error = COALESCE($7, error),
                updated_at = now()
            WHERE session_id = $1
            """,
            session_id,
            status,
            candidate_name,
            target_role,
            company,
            payload,
            error,
        )
    except Exception as exc:
        raise SessionError(
            message="Failed to set session status",
            detail=str(exc),
        ) from exc
    finally:
        await conn.close()


async def get_session_state(session_id: str) -> dict[str, Any] | None:
    """Fetch session state for polling and background processing."""
    conn = await _get_conn()
    try:
        row = await conn.fetchrow(
            f"""
            SELECT
                session_id,
                status,
                resume_storage_path,
                jd_storage_path,
                candidate_name,
                target_role,
                company,
                result,
                error
            FROM {SESSIONS_TABLE}
            WHERE session_id = $1
            """,
            session_id,
        )
        if not row:
            return None
        result = row["result"]
        if isinstance(result, str):
            # Defensive: asyncpg can return jsonb as str in some setups.
            result = json.loads(result)
        return {
            "session_id": row["session_id"],
            "status": row["status"],
            "resume_storage_path": row["resume_storage_path"],
            "jd_storage_path": row["jd_storage_path"],
            "candidate_name": row.get("candidate_name"),
            "target_role": row.get("target_role"),
            "company": row.get("company"),
            "result": result,
            "error": row.get("error"),
        }
    except Exception as exc:
        raise SessionError(
            message="Failed to get session state",
            detail=str(exc),
        ) from exc
    finally:
        await conn.close()

