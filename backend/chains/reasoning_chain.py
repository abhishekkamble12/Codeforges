"""LangChain chain for generating per-module reasoning traces."""

from typing import Any

from core.logging import get_logger
from services.groq_service import call_groq_with_fallback

logger = get_logger("reasoning_chain")

REASONING_PROMPT_TEMPLATE = """Given that {candidate_name} is applying for {job_title} at {company}, \
they currently have {existing_skills} but lack {gap_skill}. \
In exactly 2 sentences, explain: (1) why this skill is critical for this role, \
(2) how it builds on their existing knowledge. \
Be specific, encouraging, and professional."""


async def generate_reasoning_trace(
    candidate_name: str,
    job_title: str,
    company: str,
    existing_skills: list[str],
    gap_skill: str,
) -> dict[str, Any]:
    """Generate a reasoning trace for why a learning module is recommended.

    Args:
        candidate_name: Name of the candidate.
        job_title: Target job title.
        company: Target company name.
        existing_skills: List of candidate's current skill names.
        gap_skill: The skill this module aims to teach.

    Returns:
        Dict with 'reasoning' text and 'usage' token data.
    """
    skills_str = ", ".join(existing_skills[:10]) if existing_skills else "no directly relevant skills"

    prompt = REASONING_PROMPT_TEMPLATE.format(
        candidate_name=candidate_name,
        job_title=job_title,
        company=company,
        existing_skills=skills_str,
        gap_skill=gap_skill,
    )

    messages = [
        {"role": "system", "content": "You are a career development advisor. Be concise and specific."},
        {"role": "user", "content": prompt},
    ]

    try:
        result = await call_groq_with_fallback(
            messages=messages,
            temperature=0.4,
            max_tokens=200,
        )
        reasoning = result["content"].strip()
        logger.info(f"Generated reasoning for skill: {gap_skill}")
        return {
            "reasoning": reasoning,
            "usage": result.get("usage", {}),
            "provider": result.get("provider", "unknown"),
        }

    except Exception as exc:
        logger.warning(f"Reasoning generation failed for {gap_skill}: {exc}")
        return {
            "reasoning": (
                f"Learning {gap_skill} is essential for the {job_title} role, "
                f"building on {candidate_name}'s existing experience to bridge "
                f"a critical competency gap."
            ),
            "usage": {},
            "provider": "fallback",
        }


async def generate_path_summary(
    candidate_name: str,
    job_title: str,
    company: str,
    total_modules: int,
    total_hours: float,
    top_gaps: list[str],
) -> dict[str, Any]:
    """Generate an overall summary of the learning path.

    Args:
        candidate_name: Candidate name.
        job_title: Target role.
        company: Target company.
        total_modules: Number of modules in the path.
        total_hours: Total estimated learning hours.
        top_gaps: Names of the most critical gap skills.

    Returns:
        Dict with 'summary' text and usage metadata.
    """
    gaps_str = ", ".join(top_gaps[:5])
    prompt = (
        f"Write a 3-sentence professional summary for {candidate_name}'s personalized "
        f"learning path targeting the {job_title} role at {company}. The path has "
        f"{total_modules} modules covering {total_hours:.0f} hours of learning. "
        f"Key areas to develop: {gaps_str}. Be encouraging and specific."
    )

    messages = [
        {"role": "system", "content": "You are a career development advisor. Be professional and concise."},
        {"role": "user", "content": prompt},
    ]

    try:
        result = await call_groq_with_fallback(
            messages=messages,
            temperature=0.4,
            max_tokens=300,
        )
        return {
            "summary": result["content"].strip(),
            "usage": result.get("usage", {}),
            "provider": result.get("provider", "unknown"),
        }
    except Exception as exc:
        logger.warning(f"Path summary generation failed: {exc}")
        return {
            "summary": (
                f"This personalized learning path for {candidate_name} contains "
                f"{total_modules} modules totaling approximately {total_hours:.0f} hours. "
                f"It systematically addresses gaps in {gaps_str} to prepare for the "
                f"{job_title} role at {company}."
            ),
            "usage": {},
            "provider": "fallback",
        }
