from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.video import VideoCreateRequest, VideoJobResponse, VideoStatusResponse
from app.services.video_service import create_video_job, get_video_job, process_video

router = APIRouter(prefix="/videos", tags=["Videos"])


@router.post("", response_model=VideoJobResponse, status_code=status.HTTP_202_ACCEPTED)
def create_video(
    request: VideoCreateRequest,
    background_tasks: BackgroundTasks,
    db: Annotated[Session, Depends(get_db)],
):

    job = create_video_job(db, request)

    background_tasks.add_task(process_video, job.id, request.source, request.language)

    return {
        "video_id": job.id,
        "status": job.status,
        "message": "Video processing has been started",
    }


@router.get("/{video_id}/status", response_model=VideoStatusResponse)
def get_video_status(video_id: str, db: Annotated[Session, Depends(get_db)]):

    job = get_video_job(db, video_id)

    if not job:
        raise HTTPException(status_code=404, detail="Video job not found")

    return {
        "video_id": job.id,
        "status": job.status,
        "result": job.result,
        "error": job.error,
    }
