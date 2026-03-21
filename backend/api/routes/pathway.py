"""Pathway retrieval endpoint for polling pipeline results."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from models.request_response import PathwayStatusResponse
from core.logging import get_logger
from services.sessions_service import get_session_state

logger = get_logger("pathway")

router = APIRouter()


@router.get("/pathway/{session_id}")
async def get_pathway(session_id: str):
    """Retrieve the learning pathway for a completed analysis session.

    Polling-friendly: returns status while processing, full results on completion.

    Args:
        session_id: UUID from the upload/analyze step.

    Returns:
        Full LearningPath JSON when complete, or status when still processing.
    """
    session = await get_session_state(session_id)

    if not session:
        raise HTTPException(
            status_code=404,
            detail=f"Session {session_id} not found.",
        )

    status = session.get("status", "pending")

    if status == "complete":
        result = session.get("result", {})
        logger.info(f"Returning completed pathway for session {session_id}")
        return JSONResponse(
            content={
                "session_id": session_id,
                "status": "complete",
                "message": "Analysis completed successfully.",
                "result": result,
            }
        )

    if status == "failed":
        error_msg = session.get("error", "Unknown error")
        return JSONResponse(
            content={
                "session_id": session_id,
                "status": "failed",
                "message": error_msg,
            },
            status_code=200,
        )

    return PathwayStatusResponse(
        session_id=session_id,
        status=status,
        message=f"Pipeline is {status}. Please poll again in a few seconds.",
    )
