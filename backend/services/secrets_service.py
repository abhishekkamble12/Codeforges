"""Application secret storage backed by Supabase/Postgres.

This lets us keep the runtime configuration minimal (only Supabase URL,
service role key, anon key, and DATABASE_URL in `.env`) while still
supporting private API keys like Groq.
"""

from __future__ import annotations

from core.config import get_settings
from core.exceptions import ConfigurationError

import asyncpg


SECRETS_TABLE = "app_secrets"


async def _get_conn() -> asyncpg.Connection:
    settings = get_settings()
    if not settings.DATABASE_URL:
        raise ConfigurationError(
            "DATABASE_URL is required but not set",
            detail="Set DATABASE_URL to your Supabase Postgres connection string.",
        )
    return await asyncpg.connect(settings.DATABASE_URL)


async def ensure_secrets_schema() -> None:
    """Create the secrets table if it doesn't exist."""
    conn = await _get_conn()
    try:
        await conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {SECRETS_TABLE} (
                key         text PRIMARY KEY,
                value       text NOT NULL,
                updated_at  timestamptz NOT NULL DEFAULT now()
            );
            """
        )
    finally:
        await conn.close()


async def get_secret(key: str) -> str:
    """Fetch a secret value by key."""
    conn = await _get_conn()
    try:
        row = await conn.fetchrow(
            f"SELECT value FROM {SECRETS_TABLE} WHERE key = $1",
            key,
        )
        if not row:
            raise ConfigurationError(
                f"Missing app secret '{key}'",
                detail=f"Insert '{key}' into {SECRETS_TABLE}.",
            )
        return str(row["value"])
    finally:
        await conn.close()

