"""LangChain chain for extracting structured requirements from a job description."""

import json
from typing import Any

from langchain_core.output_parsers import JsonOutputParser

from core.logging import get_logger
from services.groq_service import call_groq_with_fallback

logger = get_logger("jd_chain")

JD_SYSTEM_PROMPT = """You are a senior talent acquisition specialist who analyzes job descriptions.
Extract ALL required and preferred skills from the job description text.
For each skill, assess how critical it is to the role (weight 0.0-1.0).
Return ONLY valid JSON. Never invent requirements not mentioned in the text.

OUTPUT FORMAT (strict):
{{
  "role_title": "string",
  "required_skills": [
    {{
      "name": "string (normalized, title case)",
      "category": "technical|soft|domain|tool|certification",
      "required_proficiency": "beginner|intermediate|advanced|expert",
      "role_weight": float between 0.0 and 1.0,
      "context": "exact quote from JD mentioning this requirement"
    }}
  ],
  "preferred_skills": [
    {{
      "name": "string",
      "category": "string",
      "required_proficiency": "string",
      "role_weight": float,
      "context": "string"
    }}
  ],
  "experience_years_min": int or null,
  "education_requirements": ["string"]
}}"""

JD_HUMAN_PROMPT = "Extract all role requirements from this job description:\n\n{text}"


async def extract_jd_requirements(text: str) -> dict[str, Any]:
    """Extract structured requirements from job description text.

    Args:
        text: Raw JD text.

    Returns:
        Dict with parsed requirements and usage metadata.

    Raises:
        SkillExtractionError: If extraction fails.
    """
    from core.exceptions import SkillExtractionError

    messages = [
        {"role": "system", "content": JD_SYSTEM_PROMPT},
        {"role": "user", "content": JD_HUMAN_PROMPT.format(text=text)},
    ]

    try:
        result = await call_groq_with_fallback(
            messages=messages,
            temperature=0.1,
            max_tokens=2000,
        )
        content = result["content"]
        parser = JsonOutputParser()
        parsed = parser.parse(content)

        required_count = len(parsed.get("required_skills", []))
        preferred_count = len(parsed.get("preferred_skills", []))
        logger.info(
            f"Extracted JD: {required_count} required, {preferred_count} preferred skills",
            extra={"extra_data": {"provider": result.get("provider", "unknown")}},
        )

        return {
            "data": parsed,
            "usage": result.get("usage", {}),
            "provider": result.get("provider", "unknown"),
        }

    except json.JSONDecodeError as exc:
        raise SkillExtractionError(
            message="Failed to parse JD extraction output as JSON",
            detail=str(exc),
        )
    except Exception as exc:
        raise SkillExtractionError(
            message="JD extraction chain failed", detail=str(exc)
        )
