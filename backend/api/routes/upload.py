"""Upload endpoint for resume and JD files to S3."""

import uuid

from fastapi import APIRouter, UploadFile, File, HTTPException

from models.request_response import UploadResponse
from core.config import get_settings
from core.logging import get_logger
from core.exceptions import FileValidationError, StorageError
from services.s3_service import upload_file
from services.redis_service import store_session_state

logger = get_logger("upload")

router = APIRouter()

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
}


def _validate_file(file: UploadFile, label: str) -> None:
    """Validate file type and size constraints.

    Args:
        file: Uploaded file.
        label: Human label for error messages ('resume' or 'jd').

    Raises:
        HTTPException: If validation fails.
    """
    settings = get_settings()

    if not file.filename:
        raise HTTPException(status_code=400, detail=f"{label} filename is required")

    ext = "." + file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"{label} must be PDF, DOCX, or TXT (got {ext})",
        )


@router.post("/upload", response_model=UploadResponse)
async def upload_documents(
    resume_file: UploadFile = File(..., description="Resume file (PDF/DOCX/TXT)"),
    jd_file: UploadFile = File(..., description="Job description file (PDF/DOCX/TXT)"),
) -> UploadResponse:
    """Upload resume and job description files to S3.

    Validates file types (PDF/DOCX/TXT only) and size (max 10MB),
    then uploads to S3 and returns a session_id for subsequent API calls.

    Args:
        resume_file: Resume document upload.
        jd_file: Job description document upload.

    Returns:
        UploadResponse with session_id and S3 keys.
    """
    settings = get_settings()
    _validate_file(resume_file, "Resume")
    _validate_file(jd_file, "Job description")

    resume_content = await resume_file.read()
    jd_content = await jd_file.read()

    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if len(resume_content) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"Resume exceeds {settings.MAX_FILE_SIZE_MB}MB limit",
        )
    if len(jd_content) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"JD exceeds {settings.MAX_FILE_SIZE_MB}MB limit",
        )

    session_id = str(uuid.uuid4())

    resume_ext = resume_file.filename.rsplit(".", 1)[-1].lower()
    jd_ext = jd_file.filename.rsplit(".", 1)[-1].lower()
    resume_s3_key = f"uploads/{session_id}/resume.{resume_ext}"
    jd_s3_key = f"uploads/{session_id}/jd.{jd_ext}"

    try:
        await upload_file(
            resume_content, resume_s3_key,
            content_type=resume_file.content_type or "application/octet-stream",
        )
        await upload_file(
            jd_content, jd_s3_key,
            content_type=jd_file.content_type or "application/octet-stream",
        )
    except StorageError as exc:
        raise HTTPException(status_code=502, detail=f"S3 upload failed: {exc.message}")

    await store_session_state(session_id, {
        "session_id": session_id,
        "resume_s3_key": resume_s3_key,
        "jd_s3_key": jd_s3_key,
        "status": "uploaded",
    })

    logger.info(f"Files uploaded for session {session_id}")

    return UploadResponse(
        session_id=session_id,
        resume_s3_key=resume_s3_key,
        jd_s3_key=jd_s3_key,
        status="uploaded",
    )
