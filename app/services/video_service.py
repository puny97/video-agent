import logging

from sqlalchemy.orm import Session

from app.db.models.video import VideoJob
from app.schemas.video import VideoCreateRequest

logger = logging.getLogger(__name__)


def create_video_job(db: Session, request: VideoCreateRequest) -> VideoJob:

    job = VideoJob(source=request.source, language=request.language, status="queued")

    db.add(job)
    db.commit()
    db.refresh(job)

    return job


def get_video_job(db: Session, video_id: str) -> VideoJob | None:
    return db.get(VideoJob, video_id)
