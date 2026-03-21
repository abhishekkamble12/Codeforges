"""LangChain chain for skill gap analysis between candidate and role requirements."""

from typing import Any

from core.logging import get_logger
from core.config import get_settings
from models.skill import ProficiencyLevel, PROFICIENCY_SCORE_MAP, GapType
from services.embedding_service import embed_text, cosine_similarity

logger = get_logger("gap_chain")


def _proficiency_score(level: str) -> float:
    """Convert a proficiency string to a numeric score."""
    mapping = {
        "beginner": 0.25,
        "intermediate": 0.50,
        "advanced": 0.75,
        "expert": 1.0,
    }
    return mapping.get(level.lower(), 0.0)


async def analyze_skill_gaps(
    candidate_skills: list[dict[str, Any]],
    required_skills: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compute skill gaps with priority and severity scoring.

    Algorithm:
    1. Exact match on normalized names.
    2. Semantic match via embedding cosine similarity (threshold 0.88).
    3. Compute gap_severity = role_weight * (1 - candidate_level_score).
    4. Classify gap_type: missing, needs_upgrade, or adjacent.
    5. Sort by severity descending, return top 15.

    Args:
        candidate_skills: Skills extracted from resume.
        required_skills: Skills required by the JD.

    Returns:
        Gap analysis result dict.
    """
    settings = get_settings()
    matched_skills: list[dict] = []
    gaps: list[dict] = []

    candidate_map: dict[str, dict] = {
        s["name"].lower().strip(): s for s in candidate_skills
    }

    candidate_embeddings: dict[str, list[float]] = {}
    for skill in candidate_skills:
        name = skill["name"].lower().strip()
        candidate_embeddings[name] = await embed_text(skill["name"])

    for req in required_skills:
        req_name = req["name"].lower().strip()
        role_weight = float(req.get("role_weight", 0.5))
        required_prof = req.get("required_proficiency", "intermediate")

        if req_name in candidate_map:
            cand = candidate_map[req_name]
            cand_score = _proficiency_score(cand.get("proficiency", "beginner"))
            req_score = _proficiency_score(required_prof)

            if cand_score >= req_score:
                matched_skills.append({"name": req["name"], "type": "exact_match"})
                continue
            else:
                severity = role_weight * (1.0 - cand_score)
                gaps.append({
                    "skill_name": req["name"],
                    "gap_type": GapType.NEEDS_UPGRADE.value,
                    "gap_severity": round(severity, 3),
                    "required_proficiency": required_prof,
                    "current_proficiency": cand.get("proficiency", "beginner"),
                    "role_weight": role_weight,
                    "onet_code": req.get("onet_code", ""),
                })
                continue

        req_embedding = await embed_text(req["name"])
        best_sim = 0.0
        best_cand: dict | None = None

        for cand_name, cand_emb in candidate_embeddings.items():
            sim = cosine_similarity(req_embedding, cand_emb)
            if sim > best_sim:
                best_sim = sim
                best_cand = candidate_map.get(cand_name)

        if best_sim >= settings.GAP_SIMILARITY_THRESHOLD and best_cand:
            cand_score = _proficiency_score(best_cand.get("proficiency", "beginner"))
            req_score = _proficiency_score(required_prof)

            if cand_score >= req_score:
                matched_skills.append({
                    "name": req["name"],
                    "type": "semantic_match",
                    "similarity": round(best_sim, 4),
                })
                continue
            else:
                severity = role_weight * (1.0 - cand_score)
                gaps.append({
                    "skill_name": req["name"],
                    "gap_type": GapType.NEEDS_UPGRADE.value,
                    "gap_severity": round(severity, 3),
                    "required_proficiency": required_prof,
                    "current_proficiency": best_cand.get("proficiency", "beginner"),
                    "role_weight": role_weight,
                    "onet_code": req.get("onet_code", ""),
                })
                continue

        if best_sim >= 0.6:
            gap_type = GapType.ADJACENT.value
            current_prof = best_cand.get("proficiency", "beginner") if best_cand else "none"
        else:
            gap_type = GapType.MISSING.value
            current_prof = "none"

        severity = role_weight * 1.0
        gaps.append({
            "skill_name": req["name"],
            "gap_type": gap_type,
            "gap_severity": round(severity, 3),
            "required_proficiency": required_prof,
            "current_proficiency": current_prof,
            "role_weight": role_weight,
            "onet_code": req.get("onet_code", ""),
        })

    gaps.sort(key=lambda g: g["gap_severity"], reverse=True)
    top_gaps = gaps[:15]

    total_required = len(required_skills)
    matched_count = len(matched_skills)
    coverage = (matched_count / total_required * 100.0) if total_required > 0 else 0.0

    logger.info(
        f"Gap analysis: {matched_count}/{total_required} matched, {len(top_gaps)} gaps"
    )

    return {
        "candidate_skills_count": len(candidate_skills),
        "required_skills_count": total_required,
        "matched_count": matched_count,
        "coverage_percent": round(coverage, 1),
        "gaps": top_gaps,
        "matched_skills": matched_skills,
    }
