"""Agent 1: Document parsing (PDF/DOCX) and text chunking with Qdrant indexing."""

import io
import time
from typing import Any

import fitz  # PyMuPDF
from docx import Document as DocxDocument

from agents.state import OnboardingState
from core.logging import get_logger
from core.exceptions import DocumentParsingError
from services.s3_service import download_file
from services.embedding_service import embed_texts
from services.qdrant_service import (
    upsert_points,
    RESUME_CHUNKS_COLLECTION,
    delete_by_filter,
)

logger = get_logger("parser_agent")

CHUNK_SIZE_CHARS = 2000  # ~512 tokens at ~4 chars/token
CHUNK_OVERLAP_CHARS = 200


def _extract_pdf_text(content: bytes) -> str:
    """Extract text from a PDF preserving section structure.

    Args:
        content: Raw PDF bytes.

    Returns:
        Extracted plain text.
    """
    try:
        doc = fitz.open(stream=content, filetype="pdf")
        pages = []
        for page in doc:
            pages.append(page.get_text("text"))
        doc.close()
        return "\n\n".join(pages)
    except Exception as exc:
        raise DocumentParsingError(
            message="PDF extraction failed", detail=str(exc)
        )


def _extract_docx_text(content: bytes) -> str:
    """Extract text from a DOCX file.

    Args:
        content: Raw DOCX bytes.

    Returns:
        Extracted plain text.
    """
    try:
        doc = DocxDocument(io.BytesIO(content))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n\n".join(paragraphs)
    except Exception as exc:
        raise DocumentParsingError(
            message="DOCX extraction failed", detail=str(exc)
        )


def _extract_text(content: bytes, key: str) -> str:
    """Route to the correct extractor based on file extension.

    Args:
        content: Raw file bytes.
        key: S3 key (used to determine file type).

    Returns:
        Extracted text.
    """
    lower_key = key.lower()
    if lower_key.endswith(".pdf"):
        return _extract_pdf_text(content)
    elif lower_key.endswith(".docx"):
        return _extract_docx_text(content)
    elif lower_key.endswith(".txt"):
        return content.decode("utf-8", errors="replace")
    else:
        raise DocumentParsingError(
            message=f"Unsupported file type: {key}",
            detail="Only PDF, DOCX, and TXT files are supported.",
        )


def _chunk_text(text: str) -> list[str]:
    """Split text into overlapping chunks of approximately CHUNK_SIZE_CHARS.

    Args:
        text: Full document text.

    Returns:
        List of text chunks.
    """
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = start + CHUNK_SIZE_CHARS
        chunk = text[start:end]
        if chunk.strip():
            chunks.append(chunk.strip())
        start = end - CHUNK_OVERLAP_CHARS
    return chunks if chunks else [text.strip()] if text.strip() else []


async def document_parser(state: OnboardingState) -> dict[str, Any]:
    """Parse uploaded documents from S3 and extract raw text.

    Downloads resume and JD from S3, extracts text via PyMuPDF/python-docx,
    then chunks the resume for embedding.

    Args:
        state: Current pipeline state with S3 keys.

    Returns:
        State updates with raw text and chunks.
    """
    start = time.monotonic()
    logger.info(f"[document_parser] ENTER session={state.get('session_id', 'unknown')}")

    try:
        resume_content = await download_file(state["resume_s3_key"])
        raw_resume = _extract_text(resume_content, state["resume_s3_key"])
    except DocumentParsingError:
        raise
    except Exception as exc:
        raise DocumentParsingError(
            message="Failed to download/parse resume", detail=str(exc)
        )

    try:
        jd_content = await download_file(state["jd_s3_key"])
        raw_jd = _extract_text(jd_content, state["jd_s3_key"])
    except DocumentParsingError:
        raise
    except Exception as exc:
        raise DocumentParsingError(
            message="Failed to download/parse JD", detail=str(exc)
        )

    resume_chunks = _chunk_text(raw_resume)
    jd_chunks = _chunk_text(raw_jd)

    elapsed = int((time.monotonic() - start) * 1000)
    logger.info(
        f"[document_parser] EXIT elapsed={elapsed}ms "
        f"resume_len={len(raw_resume)} jd_len={len(raw_jd)} "
        f"resume_chunks={len(resume_chunks)} jd_chunks={len(jd_chunks)}"
    )

    return {
        "raw_text_resume": raw_resume,
        "raw_text_jd": raw_jd,
        "resume_chunks": resume_chunks,
        "jd_chunks": jd_chunks,
    }


async def skill_extractor(state: OnboardingState) -> dict[str, Any]:
    """Extract structured skills from resume and JD text using LLM chains.

    Uses the extraction_chain for resume and jd_chain for JD, with
    automatic Groq→Bedrock failover.

    Args:
        state: Pipeline state with raw text.

    Returns:
        State updates with candidate and required skills lists.
    """
    start = time.monotonic()
    logger.info(f"[skill_extractor] ENTER session={state.get('session_id', 'unknown')}")

    from chains.extraction_chain import extract_skills_from_text
    from chains.jd_chain import extract_jd_requirements
    from services.onet_service import normalize_skill

    resume_result = await extract_skills_from_text(state["raw_text_resume"])
    candidate_skills = resume_result["data"].get("skills", [])

    for skill in candidate_skills:
        onet_match = await normalize_skill(skill["name"])
        if onet_match:
            skill["onet_code"] = onet_match.get("onet_code", "")
            skill["name"] = onet_match.get("name", skill["name"])

    jd_result = await extract_jd_requirements(state["raw_text_jd"])
    required_skills = jd_result["data"].get("required_skills", [])
    preferred_skills = jd_result["data"].get("preferred_skills", [])

    for skill in required_skills:
        onet_match = await normalize_skill(skill["name"])
        if onet_match:
            skill["onet_code"] = onet_match.get("onet_code", "")
            skill["name"] = onet_match.get("name", skill["name"])

    groq_tokens = 0
    bedrock_tokens = 0
    for res in [resume_result, jd_result]:
        usage = res.get("usage", {})
        total = usage.get("total_tokens", 0)
        if res.get("provider") == "bedrock":
            bedrock_tokens += total
        else:
            groq_tokens += total

    elapsed = int((time.monotonic() - start) * 1000)
    logger.info(
        f"[skill_extractor] EXIT elapsed={elapsed}ms "
        f"candidate_skills={len(candidate_skills)} "
        f"required_skills={len(required_skills)}"
    )

    return {
        "candidate_skills": candidate_skills,
        "required_skills": required_skills,
        "preferred_skills": preferred_skills,
        "groq_tokens_used": state.get("groq_tokens_used", 0) + groq_tokens,
        "bedrock_tokens_used": state.get("bedrock_tokens_used", 0) + bedrock_tokens,
    }


async def embedding_indexer(state: OnboardingState) -> dict[str, Any]:
    """Embed document chunks and store them in Qdrant for semantic search.

    Args:
        state: Pipeline state with text chunks.

    Returns:
        State update confirming indexing completion.
    """
    start = time.monotonic()
    logger.info(f"[embedding_indexer] ENTER session={state.get('session_id', 'unknown')}")
    session_id = state.get("session_id", "unknown")

    await delete_by_filter(RESUME_CHUNKS_COLLECTION, "session_id", session_id)

    all_chunks = []
    sources = []
    for chunk in state.get("resume_chunks", []):
        all_chunks.append(chunk)
        sources.append("resume")
    for chunk in state.get("jd_chunks", []):
        all_chunks.append(chunk)
        sources.append("jd")

    if all_chunks:
        embeddings = await embed_texts(all_chunks)
        points = []
        for i, (chunk, source, emb) in enumerate(zip(all_chunks, sources, embeddings)):
            points.append({
                "id": i,
                "vector": emb,
                "payload": {
                    "session_id": session_id,
                    "chunk_index": i,
                    "text": chunk[:500],
                    "source": source,
                },
            })
        await upsert_points(RESUME_CHUNKS_COLLECTION, points)

    elapsed = int((time.monotonic() - start) * 1000)
    logger.info(f"[embedding_indexer] EXIT elapsed={elapsed}ms chunks={len(all_chunks)}")

    return {"skills_indexed": True}
