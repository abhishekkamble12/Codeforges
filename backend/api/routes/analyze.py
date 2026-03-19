"""Analyze endpoint triggering the full LangGraph pipeline."""

from fastapi import APIRouter, BackgroundTasks, HTTPException

from models.request_response import AnalyzeRequest, AnalyzeResponse
from core.logging import get_logger
from services.redis_service import get_session_state, store_session_state

logger = get_logger("analyze")

router = APIRouter()


async def _run_analysis(session_id: str, candidate_name: str, target_role: str, company: str) -> None:
    """Background task that executes the full LangGraph pipeline.

    Updates session state in Redis on start, completion, or failure.
    """
    from agents.graph import run_pipeline

    try:
        await store_session_state(session_id, {
            "session_id": session_id,
            "status": "processing",
        })

        session = await get_session_state(session_id)
        if not session:
            logger.error(f"Session not found: {session_id}")
            return

        resume_s3_key = session.get("resume_s3_key", "")
        jd_s3_key = session.get("jd_s3_key", "")

        if not resume_s3_key or not jd_s3_key:
            await store_session_state(session_id, {
                "session_id": session_id,
                "status": "failed",
                "error": "Missing S3 keys. Upload files first.",
            })
            return

        result = await run_pipeline(
            session_id=session_id,
            resume_s3_key=resume_s3_key,
            jd_s3_key=jd_s3_key,
            candidate_name=candidate_name,
            target_role=target_role,
            company=company,
        )

        await store_session_state(session_id, {
            "session_id": session_id,
            "status": "complete",
            "result": result,
        })

        logger.info(f"Pipeline completed for session {session_id}")

    except Exception as exc:
        logger.error(f"Pipeline failed for session {session_id}: {exc}")
        await store_session_state(session_id, {
            "session_id": session_id,
            "status": "failed",
            "error": str(exc)[:500],
        })


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze(
    request: AnalyzeRequest,
    background_tasks: BackgroundTasks,
) -> AnalyzeResponse:
    """Trigger the full adaptive onboarding analysis pipeline.

    Validates that the session exists, then starts the LangGraph pipeline
    as a background task. Returns immediately with a task_id for polling.

    Args:
        request: AnalyzeRequest with session_id and candidate details.
        background_tasks: FastAPI background task scheduler.

    Returns:
        AnalyzeResponse confirming pipeline was queued.
    """
    session = await get_session_state(request.session_id)
    if not session:
        raise HTTPException(
            status_code=404,
            detail=f"Session {request.session_id} not found. Upload files first.",
        )

    current_status = session.get("status", "")
    if current_status == "processing":
        return AnalyzeResponse(
            task_id=request.session_id,
            status="processing",
            message="Analysis is already in progress.",
        )

    background_tasks.add_task(
        _run_analysis,
        session_id=request.session_id,
        candidate_name=request.candidate_name,
        target_role=request.target_role,
        company=request.company,
    )

    logger.info(f"Analysis queued for session {request.session_id}")

    return AnalyzeResponse(
        task_id=request.session_id,
        status="processing",
        message="Analysis pipeline started. Poll GET /api/v1/pathway/{session_id} for results.",
    )
