"""Singleton Supabase client shared by all backend services."""

from functools import lru_cache

from supabase import create_client, Client

from core.config import get_settings
from core.exceptions import ConfigurationError


@lru_cache(maxsize=1)
def get_supabase_client() -> Client:
    """Return a cached singleton Supabase client.

    Reads SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY from settings.
    Raises ConfigurationError if either value is missing or empty.
    """
    settings = get_settings()

    if not settings.SUPABASE_URL:
        raise ConfigurationError(
            "SUPABASE_URL is required but not set or empty.",
            detail="Set the SUPABASE_URL environment variable to your Supabase project URL.",
        )

    if not settings.SUPABASE_SERVICE_ROLE_KEY:
        raise ConfigurationError(
            "SUPABASE_SERVICE_ROLE_KEY is required but not set or empty.",
            detail="Set the SUPABASE_SERVICE_ROLE_KEY environment variable to your Supabase service role key.",
        )

    return create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
