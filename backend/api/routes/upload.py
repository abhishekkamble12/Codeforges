"""Upload endpoint for resume and JD files to Supabase Storage."""

import uuid

from fastapi import APIRouter, UploadFile, File, HTTPException

from models.request_response import UploadResponse
from core.config import get_settings
from core.logging import get_logger
from core.exceptions import FileValidationError, StorageError
from services.storage_service import upload_file, generate_signed_url
from services.sessions_service import create_uploaded_session

logger = get_logger("upload")

router = APIRouter()

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
}

_CONTENT_TYPE_TO_EXTENSION = {
    "application/pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "text/plain": ".txt",
}


def _infer_extension(file: UploadFile) -> str:
    """Infer the intended extension from content_type and filename.

    Some clients append suffixes like `.fix` to the filename (e.g. `resume.docx.fix`).
    In that case we still want to store it as `resume.docx`.
    """
    content_type = (file.content_type or "").lower()
    if content_type in _CONTENT_TYPE_TO_EXTENSION:
        return _CONTENT_TYPE_TO_EXTENSION[content_type]

    filename = file.filename or ""
    lower = filename.lower()
    best_ext: str = ""
    best_pos: int = -1
    for ext in ALLOWED_EXTENSIONS:
        pos = lower.rfind(ext)
        if pos != -1 and pos >= best_pos:
            best_pos = pos
            best_ext = ext
    return best_ext


def _validate_file(file: UploadFile, label: str) -> None:
    """Validate file type and size constraints.

    Args:
        file: Uploaded file.
        label: Human label for error messages ('resume' or 'jd').

    Raises:
        HTTPException: If validation fails.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail=f"{label} filename is required")

    inferred_ext = _infer_extension(file)
    if inferred_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"{label} must be PDF, DOCX, or TXT (got {inferred_ext or 'unknown'})",
        )


@router.post("/upload", response_model=UploadResponse)
async def upload_documents(
    resume_file: UploadFile = File(..., description="Resume file (PDF/DOCX/TXT)"),
    jd_file: UploadFile = File(..., description="Job description file (PDF/DOCX/TXT)"),
) -> UploadResponse:
    """Upload resume and job description files to Supabase Storage.

    Validates file types (PDF/DOCX/TXT only) and size (max 10MB),
    then uploads to storage and returns a session_id for subsequent API calls.

    Args:
        resume_file: Resume document upload.
        jd_file: Job description document upload.

    Returns:
        UploadResponse with session_id and storage paths.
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

    resume_ext = _infer_extension(resume_file).lstrip(".")
    jd_ext = _infer_extension(jd_file).lstrip(".")
    resume_storage_path = f"uploads/{session_id}/resume.{resume_ext}"
    jd_storage_path = f"uploads/{session_id}/jd.{jd_ext}"

    try:
        await upload_file(
            resume_content, resume_storage_path,
            content_type=resume_file.content_type or "application/octet-stream",
        )
        await upload_file(
            jd_content, jd_storage_path,
            content_type=jd_file.content_type or "application/octet-stream",
        )
    except StorageError as exc:
        detail = exc.message
        if exc.detail:
            detail = f"{detail} (detail: {exc.detail})"
        # Supabase Storage auth failures commonly show up as Invalid Compact JWS.
        # Returning 4xx (instead of 502) makes frontend debugging much faster.
        raw = (exc.detail or exc.message or "").lower()
        status_code = 502
        hint: str | None = None

        if "invalid compact jws" in raw or "invalid jwt" in raw:
            status_code = 403
            hint = "Check that SUPABASE_SERVICE_ROLE_KEY is set correctly (and not the anon key)."
        elif "forbidden" in raw or "not authorized" in raw:
            status_code = 403

        logger.error(
            f"Storage upload failed for session={session_id} status={status_code} detail={detail}",
        )
        if hint:
            raise HTTPException(
                status_code=status_code,
                detail=f"Storage upload failed: {detail}. {hint}",
            )
        raise HTTPException(status_code=status_code, detail=f"Storage upload failed: {detail}")

    # Provide signed URLs for immediate preview/download.
    # Signed URLs require appropriate bucket policy; errors are non-fatal.
    resume_signed_url: str | None = None
    jd_signed_url: str | None = None
    try:
        resume_signed_url = await generate_signed_url(resume_storage_path)
        jd_signed_url = await generate_signed_url(jd_storage_path)
    except Exception as exc:
        logger.warning(
            f"Signed URL generation failed for session {session_id}: {exc}",
        )

    await create_uploaded_session(
        session_id=session_id,
        resume_storage_path=resume_storage_path,
        jd_storage_path=jd_storage_path,
    )

    logger.info(f"Files uploaded for session {session_id}")

    return UploadResponse(
        session_id=session_id,
        resume_storage_path=resume_storage_path,
        jd_storage_path=jd_storage_path,
        resume_signed_url=resume_signed_url,
        jd_signed_url=jd_signed_url,
        status="uploaded",
    )
