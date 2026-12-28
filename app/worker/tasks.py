import logging

from fastapi.encoders import jsonable_encoder

from app.core.logging_config import log_context
from app.db.database import sessionLocal
from app.db.models.video import VideoJob
from app.services.exceptions import PermanentProcessingError, TransientProcessingError
from app.services.pipeline_service import run_video_pipeline
from app.worker.celery_app import celery_app

logger = logging.getLogger(__name__)


def _process_video_task(
    self,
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

    except TransientProcessingError as exc:
        retry_count = self.request.retries

        if retry_count < self.max_retries:
            countdown = min(2 ** (retry_count + 1), 60)

            logger.warning(
                "Temporary failure for video %s. Retry %s/%s.",
                video_id,
                retry_count + 1,
                self.max_retries,
            )

            with sessionLocal() as db:
                job = db.get(VideoJob, video_id)

                if job:
                    job.status = "retrying"
                    job.error = "Temporary processing issue. Retrying."
                    db.commit()

            raise self.retry(
                exc=exc,
                countdown=countdown,
            )

        # Retry limit reached.
        logger.error(
            "Retry limit exhausted for video %s",
            video_id,
        )

        with sessionLocal() as db:
            job = db.get(VideoJob, video_id)

            if job:
                job.status = "failed"
                job.error = "Video processing failed after multiple attempts."
                db.commit()

        raise

    except PermanentProcessingError:
        logger.exception(
            "Permanent processing error for video %s",
            video_id,
        )

        with sessionLocal() as db:
            job = db.get(VideoJob, video_id)

            if job:
                job.status = "failed"
                job.error = "Video processing failed due to an invalid request or configuration."
                db.commit()

        raise

    except Exception:
        # Unexpected errors are not automatically retried.
        logger.exception(
            "Unexpected processing error for video %s",
            video_id,
        )

        with sessionLocal() as db:
            job = db.get(VideoJob, video_id)

            if job:
                job.status = "failed"
                job.error = "Video processing failed. Check worker logs."
                db.commit()

        raise

    # Save successful result.
    with sessionLocal() as db:
        job = db.get(VideoJob, video_id)

        if not job:
            logger.error("Video job disappeared after processing: %s", video_id)
            return

        job.result = encoded_result
        job.status = "completed"
        job.error = None
        db.commit()

    logger.info("Video processing completed: %s", video_id)

    return {"video_id": video_id, "status": "completed"}


@celery_app.task(
    bind=True,
    name="video_agent.process_video",
    max_retries=3,
)
def process_video_task(
    self,
    video_id: str,
    source: str,
    language: str,
):
    with log_context(video_id=video_id):
        return _process_video_task(
            self,
            video_id,
            source,
            language,
        )
