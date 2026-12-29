from celery import Celery

from app.config import get_settings
from app.core.logging_config import configure_logging

settings = get_settings()

configure_logging(settings.LOG_LEVEL)

celery_app = Celery(
    "video_agent", broker=settings.REDIS_URL, include=["app.worker.tasks"]
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_ignore_result=True,
    worker_hijack_root_logger=False,
)

from app.worker import monitoring  # noqa: F401
