"""O*NET skill normalization and lookup using semantic similarity."""

import json
import hashlib
import uuid
from pathlib import Path
from typing import Any

from core.config import get_settings
from core.logging import get_logger
from services.embedding_service import embed_text, cosine_similarity
from services.vector_service import upsert_embeddings, SKILLS_TAXONOMY_TABLE

logger = get_logger("onet_service")

_onet_skills: list[dict[str, Any]] | None = None
_onet_embeddings: dict[str, list[float]] | None = None
_norm_cache: dict[str, dict[str, Any]] = {}

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_onet_skills() -> list[dict[str, Any]]:
    """Load O*NET skills from the bundled JSON file.

    Returns:
        List of O*NET skill records.
    """
    global _onet_skills
    if _onet_skills is None:
        path = DATA_DIR / "onet_skills.json"
        with open(path, "r", encoding="utf-8") as f:
            _onet_skills = json.load(f)
        logger.info(f"Loaded {len(_onet_skills)} O*NET skills")
    return _onet_skills


async def get_onet_embeddings() -> dict[str, list[float]]:
    """Get or compute embeddings for all O*NET skill names.

    Returns:
        Mapping of skill_id to embedding vector.
    """
    global _onet_embeddings
    if _onet_embeddings is not None:
        return _onet_embeddings

    skills = load_onet_skills()
    _onet_embeddings = {}
    for skill in skills:
        text = f"{skill['name']}: {skill.get('description', '')}"
        embedding = await embed_text(text)
        _onet_embeddings[skill["skill_id"]] = embedding

    logger.info(f"Computed embeddings for {len(_onet_embeddings)} O*NET skills")
    return _onet_embeddings


async def normalize_skill(skill_name: str) -> dict[str, Any] | None:
    """Normalize a skill name against the O*NET taxonomy using cosine similarity.

    Checks an in-process normalization cache, then falls back to embedding comparison.

    Args:
        skill_name: Raw skill name from extraction.

    Returns:
        Best matching O*NET skill record, or None if below threshold.
    """
    settings = get_settings()
    cache_key = f"onet_norm:{hashlib.md5(skill_name.lower().encode()).hexdigest()}"

    cached = _norm_cache.get(cache_key)
    if cached is not None:
        return cached

    skills = load_onet_skills()
    query_embedding = await embed_text(skill_name)
    onet_embeddings = await get_onet_embeddings()

    best_match: dict[str, Any] | None = None
    best_score = 0.0

    for skill in skills:
        skill_id = skill["skill_id"]
        if skill_id not in onet_embeddings:
            continue
        score = cosine_similarity(query_embedding, onet_embeddings[skill_id])
        if score > best_score:
            best_score = score
            best_match = skill

    if best_score >= settings.SKILL_SIMILARITY_THRESHOLD and best_match:
        result = {
            "skill_id": best_match["skill_id"],
            "name": best_match["name"],
            "onet_code": best_match.get("onet_code", ""),
            "category": best_match.get("category", "technical"),
            "similarity": round(best_score, 4),
        }
        _norm_cache[cache_key] = result
        return result

    return None


async def normalize_skills_batch(skill_names: list[str]) -> dict[str, dict | None]:
    """Normalize a batch of skill names against O*NET.

    Args:
        skill_names: List of raw skill names.

    Returns:
        Mapping of original name to normalized O*NET record (or None).
    """
    results = {}
    for name in skill_names:
        results[name] = await normalize_skill(name)
    return results


async def populate_supabase_taxonomy() -> int:
    """Pre-populate the skills_taxonomy table in Supabase from onet_skills.json.

    Returns:
        Number of skills upserted.
    """
    skills = load_onet_skills()
    onet_embeddings = await get_onet_embeddings()

    records = []
    for skill in skills:
        sid = skill["skill_id"]
        if sid not in onet_embeddings:
            continue
        records.append({
            "id": str(uuid.uuid4()),
            "skill_id": sid,
            "name": skill["name"],
            "category": skill.get("category", "technical"),
            "onet_code": skill.get("onet_code", ""),
            "description": skill.get("description", ""),
            "embedding": onet_embeddings[sid],
        })

    await upsert_embeddings(SKILLS_TAXONOMY_TABLE, records)

    logger.info(f"Populated Supabase taxonomy with {len(records)} skills")
    return len(records)
