import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.video import VideoJob
from app.schemas.video import VideoCreateRequest

logger = logging.getLogger(__name__)


def create_video_job(
    db: Session, request: VideoCreateRequest, user_id: str
) -> VideoJob:

    job = VideoJob(
        user_id=user_id,
        source=request.source,
        language=request.language,
        status="queued",
    )

    db.add(job)
    db.commit()
    db.refresh(job)

    return job


def get_video_job(db: Session, video_id: str, user_id: str) -> VideoJob | None:
    statement = select(VideoJob).where(
        VideoJob.id == video_id,
        VideoJob.user_id == user_id,
    )

    return db.scalar(statement)
