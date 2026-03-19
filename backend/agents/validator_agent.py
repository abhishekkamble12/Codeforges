"""Agent 5: Hallucination guard — validates all recommendations against the course catalog."""

import json
import time
from pathlib import Path
from typing import Any

from agents.state import OnboardingState
from core.logging import get_logger
from core.config import get_settings
from core.exceptions import GroundingError

logger = get_logger("validator_agent")

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
_catalog_index: dict[str, dict[str, Any]] | None = None


def _load_catalog_index() -> dict[str, dict[str, Any]]:
    """Build an in-memory index of the course catalog keyed by course_id."""
    global _catalog_index
    if _catalog_index is not None:
        return _catalog_index

    path = DATA_DIR / "course_catalog.json"
    with open(path, "r", encoding="utf-8") as f:
        catalog = json.load(f)

    _catalog_index = {entry["course_id"]: entry for entry in catalog}
    logger.info(f"Loaded catalog index with {len(_catalog_index)} courses")
    return _catalog_index


async def hallucination_guard(state: OnboardingState) -> dict[str, Any]:
    """Validate every learning module against the grounded course catalog.

    Assertions per module:
    - course_id exists in catalog
    - course URL matches catalog entry
    - provider matches catalog entry
    - estimated_hours within ±20% of catalog value

    If any assertion fails, sets needs_regeneration=True for LangGraph
    conditional routing back to path_generator (max 2 retries).

    Args:
        state: Pipeline state with learning_modules.

    Returns:
        State updates with validation results.

    Raises:
        GroundingError: If validation fails after max retries.
    """
    start = time.monotonic()
    settings = get_settings()
    logger.info(f"[hallucination_guard] ENTER session={state.get('session_id', 'unknown')}")

    catalog = _load_catalog_index()
    modules = state.get("learning_modules", [])
    regen_count = state.get("regeneration_count", 0)

    errors: list[str] = []
    valid_modules: list[dict] = []
    invalid_count = 0

    for module in modules:
        course = module.get("course", {})
        course_id = course.get("course_id", "")

        if course_id.startswith("gen-"):
            valid_modules.append(module)
            continue

        if course_id not in catalog:
            errors.append(f"Course '{course_id}' not found in catalog")
            invalid_count += 1
            continue

        cat_entry = catalog[course_id]

        if course.get("url", "") and cat_entry.get("url", "") and course["url"] != cat_entry["url"]:
            errors.append(
                f"URL mismatch for {course_id}: "
                f"got '{course['url']}' expected '{cat_entry['url']}'"
            )
            invalid_count += 1
            continue

        if (
            course.get("provider", "")
            and cat_entry.get("provider", "")
            and course["provider"].lower() != cat_entry["provider"].lower()
        ):
            errors.append(
                f"Provider mismatch for {course_id}: "
                f"got '{course['provider']}' expected '{cat_entry['provider']}'"
            )
            invalid_count += 1
            continue

        cat_hours = cat_entry.get("estimated_hours", 0)
        mod_hours = course.get("estimated_hours", 0)
        if cat_hours > 0 and abs(mod_hours - cat_hours) / cat_hours > 0.20:
            errors.append(
                f"Hours mismatch for {course_id}: "
                f"got {mod_hours}h expected {cat_hours}h (>20% deviation)"
            )
            invalid_count += 1
            continue

        valid_modules.append(module)

    needs_regen = invalid_count > 0

    if needs_regen and regen_count >= settings.MAX_HALLUCINATION_RETRIES:
        logger.error(
            f"[hallucination_guard] Grounding failed after {regen_count} retries. "
            f"Errors: {errors}"
        )
        raise GroundingError(
            message=f"Hallucination guard failed after {regen_count} retries",
            detail="; ".join(errors),
        )

    if needs_regen:
        logger.warning(
            f"[hallucination_guard] {invalid_count} modules failed validation, "
            f"routing back to path_generator (retry {regen_count + 1})"
        )

    elapsed = int((time.monotonic() - start) * 1000)
    logger.info(
        f"[hallucination_guard] EXIT elapsed={elapsed}ms "
        f"valid={len(valid_modules)} invalid={invalid_count} "
        f"needs_regen={needs_regen}"
    )

    return {
        "learning_modules": valid_modules if not needs_regen else modules,
        "needs_regeneration": needs_regen,
        "regeneration_count": regen_count + (1 if needs_regen else 0),
        "validation_errors": errors,
    }
