"""LangChain chain for extracting structured skills from resume text."""

import json
from typing import Any

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from core.logging import get_logger
from services.groq_service import call_groq_with_fallback

logger = get_logger("extraction_chain")

EXTRACTION_SYSTEM_PROMPT = """You are a senior technical recruiter and skills taxonomy expert.
Extract ALL skills from the provided text. Return ONLY valid JSON.
Never invent skills not present in the text. Be conservative.

OUTPUT FORMAT (strict):
{{
  "skills": [
    {{
      "name": "string (normalized, title case)",
      "category": "technical|soft|domain|tool|certification",
      "proficiency": "beginner|intermediate|advanced|expert",
      "evidence": "exact quote from resume proving this skill",
      "years_experience": float or null
    }}
  ]
}}"""

EXTRACTION_HUMAN_PROMPT = "Extract skills from this text:\n\n{text}"


async def extract_skills_from_text(text: str) -> dict[str, Any]:
    """Extract structured skills from raw document text using Groq/Bedrock.

    Args:
        text: Raw text from a resume or similar document.

    Returns:
        Parsed JSON dict with a "skills" list.

    Raises:
        SkillExtractionError: If extraction or parsing fails.
    """
    from core.exceptions import SkillExtractionError

    messages = [
        {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
        {"role": "user", "content": EXTRACTION_HUMAN_PROMPT.format(text=text)},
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

        if "skills" not in parsed:
            parsed = {"skills": parsed if isinstance(parsed, list) else []}

        logger.info(
            f"Extracted {len(parsed.get('skills', []))} skills",
            extra={"extra_data": {"provider": result.get("provider", "unknown")}},
        )
        return {
            "data": parsed,
            "usage": result.get("usage", {}),
            "provider": result.get("provider", "unknown"),
        }

    except json.JSONDecodeError as exc:
        raise SkillExtractionError(
            message="Failed to parse LLM skill extraction output as JSON",
            detail=str(exc),
        )
    except Exception as exc:
        raise SkillExtractionError(
            message="Skill extraction chain failed",
            detail=str(exc),
        )
