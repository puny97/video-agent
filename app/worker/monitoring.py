import logging
from time import perf_counter
from typing import Any

from celery import signals

from app.core.logging_config import log_context

logger = logging.getLogger(__name__)

# Stores task start times inside the worker process.
_task_start_times: dict[str, float] = {}


def get_video_id(
    args: tuple[Any, ...] | list[Any] | None,
    kwargs: dict[str, Any] | None,
) -> str | None:
    """Extract video_id from Celery task arguments."""

    kwargs = kwargs or {}

    video_id = kwargs.get("video_id")

    if video_id:
        return str(video_id)

    if args:
        return str(args[0])

    return None


def get_task_queue(task: Any) -> str | None:
    """Get the queue name from the Celery task request."""

    delivery_info = getattr(task.request, "delivery_info", None) or {}

    return delivery_info.get("routing_key")


@signals.task_prerun.connect
def on_task_started(
    sender: Any = None,
    task_id: str | None = None,
    task: Any = None,
    args: tuple[Any, ...] | None = None,
    kwargs: dict[str, Any] | None = None,
    **extras: Any,
) -> None:
    """Log when a Celery task starts."""

    print("DEBUG: Celery task_prerun signal triggered")

    if not task_id:
        return

    _task_start_times[task_id] = perf_counter()

    video_id = get_video_id(args, kwargs)
    task_name = getattr(sender, "name", None)

    with log_context(video_id=video_id):
        logger.info(
            "Celery task started",
            extra={
                "task_id": task_id,
                "task_name": task_name,
                "task_status": "started",
                "retry_count": getattr(task.request, "retries", 0),
                "queue": get_task_queue(task),
            },
        )


@signals.task_postrun.connect
def on_task_finished(
    sender: Any = None,
    task_id: str | None = None,
    task: Any = None,
    args: tuple[Any, ...] | None = None,
    kwargs: dict[str, Any] | None = None,
    retval: Any = None,
    state: str | None = None,
    **extras: Any,
) -> None:
    """Log when a Celery task finishes."""

    if not task_id:
        return

    start_time = _task_start_times.pop(task_id, None)

    duration_seconds = None

    if start_time is not None:
        duration_seconds = round(perf_counter() - start_time, 3)

    video_id = get_video_id(args, kwargs)
    task_name = getattr(sender, "name", None)

    with log_context(video_id=video_id):
        logger.info(
            "Celery task finished",
            extra={
                "task_id": task_id,
                "task_name": task_name,
                "task_status": state or "unknown",
                "duration_seconds": duration_seconds,
                "retry_count": getattr(task.request, "retries", 0),
                "queue": get_task_queue(task),
            },
        )


@signals.task_retry.connect
def on_task_retry(
    sender: Any = None,
    request: Any = None,
    reason: Exception | None = None,
    einfo: Any = None,
    **extras: Any,
) -> None:
    """Log when Celery schedules a retry."""

    if request is None:
        return

    task_id = request.id
    video_id = get_video_id(request.args, request.kwargs)
    task_name = getattr(sender, "name", None)

    with log_context(video_id=video_id):
        logger.warning(
            "Celery task retry scheduled",
            extra={
                "task_id": task_id,
                "task_name": task_name,
                "task_status": "retrying",
                "retry_count": request.retries,
                "retry_reason": str(reason) if reason else None,
            },
        )


@signals.task_failure.connect
def on_task_failure(
    sender: Any = None,
    task_id: str | None = None,
    exception: Exception | None = None,
    args: tuple[Any, ...] | None = None,
    kwargs: dict[str, Any] | None = None,
    traceback: Any = None,
    einfo: Any = None,
    **extras: Any,
) -> None:
    """Log a Celery task failure."""

    if not task_id:
        return

    video_id = get_video_id(args, kwargs)
    task_name = getattr(sender, "name", None)

    with log_context(video_id=video_id):
        logger.error(
            "Celery task failed",
            extra={
                "task_id": task_id,
                "task_name": task_name,
                "task_status": "failed",
                "retry_count": getattr(sender.request, "retries", 0),
                "error": str(exception) if exception else "Unknown error",
            },
            exc_info=(
                type(exception),
                exception,
                traceback,
            )
            if exception
            else None,
        )
