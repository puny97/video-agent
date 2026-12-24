
import logging

from fastapi.encoders import jsonable_encoder

from app.db.database import sessionLocal
from app.db.models.video import VideoJob
from app.services.pipeline_service import run_video_pipeline
from app.worker.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="video_agent.process_video")
def process_video_task(
    video_id: str,
    source: str,
    language: str,
):
    logger.info("Starting video processing: %s", video_id)

    # 1. Mark the job as processing.
    with sessionLocal() as db:
        job = db.get(VideoJob, video_id)

        if not job:
            logger.error("Video job not found: %s", video_id)
            return

        job.status = "processing"
        job.error = None
        db.commit()

    try:
        # 2. Run the expensive pipeline without holding a DB session.
        result = run_video_pipeline(
            source=source,
            language=language,
            video_id=video_id,
        )

        # The RAG chain cannot be stored as JSON.
        result.pop("rag_chain", None)

        encoded_result = jsonable_encoder(result)

    except Exception:
        logger.exception("Video processing failed: %s", video_id)

        # 3. Persist failure using a fresh DB session.
        with sessionLocal() as db:
            job = db.get(VideoJob, video_id)

            if job:
                job.status = "failed"
                job.error = "Video processing failed. Check worker logs."
                db.commit()

        # Let Celery record this task as failed.
        raise

    # 4. Persist successful result using another fresh DB session.
    with sessionLocal() as db:
        job = db.get(VideoJob, video_id)

        if not job:
            logger.error(
                "Video job disappeared before result was saved: %s",
                video_id,
            )
            return

        job.result = encoded_result
        job.status = "completed"
        job.error = None
        db.commit()

    logger.info("Video processing completed: %s", video_id)
