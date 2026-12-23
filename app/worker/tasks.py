import logging

from fastapi.encoders import jsonable_encoder

from app.db.database import sessionLocal
from app.db.models.video import VideoJob
from app.services.pipeline_service import run_video_pipeline
from app.worker.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(
    name="video_agent.process_video",
)
def process_video_task(video_id: str, source: str, language: str):
    logger.info("Starting video processing: %s", video_id)

    with sessionLocal() as db:
        job = db.get(VideoJob, video_id)

        if not job:
            logger.error("Video job not found: %s", video_id)
            return

        job.status = "processing"
        job.error = None
        db.commit()

        try:
            result = run_video_pipeline(
                source=source, language=language, video_id=video_id
            )

            result.pop("rag_chain", None)

            job.result = jsonable_encoder(result)
            job.status = "completed"
            job.error = None

            db.commit()

            logger.info("Video process completed: %s", video_id)

        except Exception:
            db.rollback()

            logger.exception("Video processing failed: %s", video_id)

            job = db.get(VideoJob, video_id)

            if job:
                job.status = "failed"
                job.error = "Video processing failed. Check server logs"
                db.commit()
