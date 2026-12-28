import logging
from collections.abc import Iterator
from contextlib import contextmanager
from time import perf_counter

logger = logging.getLogger(__name__)


@contextmanager
def track_duration(
    operation: str,
    *,
    video_id: str | None = None,
) -> Iterator[None]:
    """
    Measure the execution time of an operation.

    Logs the duration even if the operation raises an exception.
    """

    start_time = perf_counter()
    status = "success"

    try:
        yield
    except Exception:
        status = "failed"
        raise
    finally:
        duration = perf_counter() - start_time

        logger.info(
            "Operation completed",
            extra={
                "operation": operation,
                "duration_seconds": round(duration, 3),
                "status": status,
                "video_id": video_id,
            },
        )
