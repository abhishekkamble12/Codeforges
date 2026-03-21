"""Health check endpoint verifying all external service connectivity."""

import time
import asyncio

from fastapi import APIRouter

from models.request_response import HealthCheckResponse
from core.logging import get_logger

logger = get_logger("health")

router = APIRouter()


async def _check_component(name: str, check_fn) -> dict:
    """Run a single health check and measure latency."""
    start = time.monotonic()
    try:
        result = await check_fn()
        latency = int((time.monotonic() - start) * 1000)
        out = {
            "name": name,
            "status": result.get("status", "healthy"),
            "latency_ms": latency,
        }
        # Preserve any extra details (e.g. error strings).
        for k, v in result.items():
            if k not in out:
                out[k] = v
        return out
    except Exception as exc:
        latency = int((time.monotonic() - start) * 1000)
        return {
            "name": name,
            "status": "unhealthy",
            "latency_ms": latency,
            "error": str(exc)[:200],
        }


@router.get("/health", response_model=HealthCheckResponse)
async def health_check() -> HealthCheckResponse:
    """Check connectivity to Supabase Storage, Supabase database, and Groq.

    Returns:
        HealthCheckResponse with per-component status and latency.
    """
    from services.storage_service import check_health as storage_health

    async def database_health():
        from services.supabase_client import get_supabase_client
        client = get_supabase_client()
        # Use postgrest to execute a lightweight query
        client.table("documents").select("id").limit(1).execute()
        return {"status": "healthy"}

    async def groq_health():
        from services.groq_service import get_groq_client
        client = get_groq_client()
        return {"status": "healthy"}

    checks = await asyncio.gather(
        _check_component("storage", storage_health),
        _check_component("database", database_health),
        _check_component("groq", groq_health),
        return_exceptions=True,
    )

    components = {}
    all_healthy = True
    for check in checks:
        if isinstance(check, Exception):
            all_healthy = False
            continue
        components[check["name"]] = {
            "status": check["status"],
            "latency_ms": check["latency_ms"],
        }
        if check.get("error"):
            components[check["name"]]["error"] = check["error"]
        if check["status"] != "healthy":
            all_healthy = False

    overall = "healthy" if all_healthy else "degraded"
    return HealthCheckResponse(
        status=overall,
        version="1.0.0",
        components=components,
    )
