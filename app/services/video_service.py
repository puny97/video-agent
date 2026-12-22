import logging

from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.db.database import sessionLocal
from app.db.models.video import VideoJob
from app.schemas.video import VideoCreateRequest
from main import run_pipeline

logger = logging.getLogger(__name__)


def create_video_job(db: Session, request: VideoCreateRequest) -> VideoJob:

    job = VideoJob(source=request.source, language=request.language, status="queued")

    db.add(job)
    db.commit()
    db.refresh(job)

    return job


def get_video_job(db: Session, video_id: str) -> VideoJob | None:
    return db.get(VideoJob, video_id)


def process_video(video_id: str, source: str, language: str):

    # Background task gets its own database session.
    with sessionLocal() as db:
        job = db.get(VideoJob, video_id)

        if not job:
            logger.error("Video job %s not found", video_id)
            return

        job.status = "processing"
        db.commit()

        try:
            result = run_pipeline(source=source, language=language)

            # RAG chain cannot be stored as JSON.
            result.pop("rag_chain", None)

            job.result = jsonable_encoder(result)
            job.status = "completed"
            job.error = None

            db.commit()

        except Exception:
            logger.exception(
                "Video processing failed for job %s",
                video_id,
            )

            job.status = "failed"
            job.error = "Video processing failed. Check server logs"

            db.commit()
