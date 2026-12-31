import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.logging_config import log_context
from app.core.rate_limit import rate_limit
from app.db.database import get_db
from app.db.models.user import User
from app.schemas.video import (
    VideoChatRequest,
    VideoChatResponse,
    VideoCreateRequest,
    VideoJobResponse,
    VideoStatusResponse,
)
from app.services.video_service import create_video_job, get_video_job
from app.worker.tasks import process_video_task
from core.rag_engine import load_rag_chain

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/videos", tags=["Videos"])

CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post(
    "",
    response_model=VideoJobResponse,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(rate_limit("videos:create", 5, 60))],
)
def create_video(
    request: VideoCreateRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: CurrentUser,
):

    job = create_video_job(db, request, current_user.id)

    with log_context(video_id=job.id):
        logger.info("Video processing job created")

        try:
            process_video_task.delay(job.id, request.source, request.language)

        except Exception:
            logger.exception("Failed to enqueue video job: %s", job.id)

            job.status = "failed"
            job.error = "Unable to schedule video processing"
            db.commit()

            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Video processing service is unavailable",
            )

        return {
            "video_id": job.id,
            "status": "queued",
            "message": "Video processing has been queued",
        }


@router.post(
    "/{video_id}/chat",
    response_model=VideoChatResponse,
    dependencies=[Depends(rate_limit("videos:chat", 30, 60))],
)
def chat_with_video(
    video_id: str,
    request: VideoChatRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: CurrentUser,
):

    job = get_video_job(db, video_id, current_user.id)

    if not job:
        raise HTTPException(status_code=404, detail="Video not found")

    if job.status != "completed":
        raise HTTPException(
            status_code=409,
            detail=f"Video is not ready for chat. Current status: {job.status}",
        )

    try:
        rag_chain = load_rag_chain(video_id)

        answer = rag_chain.invoke(request.question)

        return {"video_id": video_id, "question": request.question, "answer": answer}

    except Exception:
        logger.exception("Failed to answer question for video: %s", video_id)

        raise HTTPException(status_code=500, detail="Unable to answer the question")


@router.get(
    "/{video_id}/status",
    response_model=VideoStatusResponse,
    dependencies=[
        Depends(rate_limit("videos:status", 60, 60)),
    ],
)
def get_video_status(
    video_id: str, db: Annotated[Session, Depends(get_db)], current_user: CurrentUser
):

    job = get_video_job(db, video_id, current_user.id)

    if not job:
        raise HTTPException(status_code=404, detail="Video job not found")

    return {
        "video_id": job.id,
        "status": job.status,
        "result": job.result,
        "error": job.error,
    }
