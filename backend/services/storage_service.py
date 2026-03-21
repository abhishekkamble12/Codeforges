"""Supabase Storage service.

All operations target the ``uploads`` bucket via the supabase-py storage client.
Raises ``StorageError`` on any Supabase Storage exception.
No object-storage SDK imports.
"""

from __future__ import annotations

from typing import Any

from core.exceptions import StorageError
from services.supabase_client import get_supabase_client

BUCKET = "uploads"


async def upload_file(file_content: bytes, path: str, content_type: str) -> str:
    """Upload *file_content* to the ``uploads`` bucket at *path*.

    Returns the storage path (object key) of the uploaded file.
    Raises ``StorageError`` on any Supabase Storage exception.
    """
    try:
        client = get_supabase_client()
        client.storage.from_(BUCKET).upload(
            path,
            file_content,
            {"content-type": content_type},
        )
        return path
    except StorageError:
        raise
    except Exception as exc:
        raise StorageError(
            f"Failed to upload file to '{path}'",
            detail=str(exc),
        ) from exc


async def download_file(path: str) -> bytes:
    """Download and return the raw bytes stored at *path* in the ``uploads`` bucket.

    Raises ``StorageError`` on any Supabase Storage exception.
    """
    try:
        client = get_supabase_client()
        data = client.storage.from_(BUCKET).download(path)
        return data
    except StorageError:
        raise
    except Exception as exc:
        raise StorageError(
            f"Failed to download file from '{path}'",
            detail=str(exc),
        ) from exc


async def generate_signed_url(path: str, expiry: int = 3600) -> str:
    """Return a signed URL for *path* valid for *expiry* seconds (default 3600).

    Raises ``StorageError`` on any Supabase Storage exception.
    """
    try:
        client = get_supabase_client()
        response = client.storage.from_(BUCKET).create_signed_url(path, expiry)
        # supabase-py returns a dict with a 'signedURL' key
        signed_url: str = response.get("signedURL") or response.get("signedUrl") or ""
        if not signed_url:
            raise StorageError(
                f"Signed URL generation returned an empty URL for '{path}'",
                detail=str(response),
            )
        return signed_url
    except StorageError:
        raise
    except Exception as exc:
        raise StorageError(
            f"Failed to generate signed URL for '{path}'",
            detail=str(exc),
        ) from exc


async def check_health() -> dict[str, Any]:
    """Perform a lightweight liveness check against Supabase Storage.

    Returns ``{"status": "healthy"}`` on success or
    ``{"status": "unhealthy", "error": <message>}`` on failure.
    """
    try:
        client = get_supabase_client()
        # list() with a limit of 1 is the lightest operation available
        client.storage.from_(BUCKET).list(options={"limit": 1})
        return {"status": "healthy"}
    except Exception as exc:
        return {"status": "unhealthy", "error": str(exc)}
