import json
import logging
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime

request_id_var: ContextVar[str | None] = ContextVar(
    "request_id",
    default=None,
)

video_id_var: ContextVar[str | None] = ContextVar(
    "video_id",
    default=None,
)


@contextmanager
def log_context(
    *,
    request_id: str | None = None,
    video_id: str | None = None,
) -> Iterator[None]:
    request_token = None
    video_token = None

    if request_id is not None:
        request_token = request_id_var.set(request_id)

    if video_id is not None:
        video_token = video_id_var.set(video_id)

    try:
        yield
    finally:
        if request_token is not None:
            request_id_var.reset(request_token)

        if video_token is not None:
            video_id_var.reset(video_token)


class JSONFormatter(logging.Formatter):
    """Convert Python log records into structured JSON."""

    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.fromtimestamp(
                record.created,
                tz=UTC,
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        request_id = request_id_var.get()
        video_id = video_id_var.get()

        if request_id:
            log_data["request_id"] = request_id

        if video_id:
            log_data["video_id"] = video_id

        # Include approved structured metrics and Celery fields.
        for field in (
            "operation",
            "duration_seconds",
            "status",
            "task_id",
            "task_name",
            "task_status",
            "retry_count",
            "queue",
            "retry_reason",
            "error",
        ):
            if hasattr(record, field):
                log_data[field] = getattr(record, field)

        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        if record.stack_info:
            log_data["stack"] = self.formatStack(record.stack_info)

        return json.dumps(log_data, default=str)


def configure_logging(log_level: str = "INFO") -> None:
    """Configure application-wide JSON logging."""

    root_logger = logging.getLogger()

    level = getattr(logging, log_level.upper(), logging.INFO)
    root_logger.setLevel(level)

    for handler in root_logger.handlers:
        if isinstance(handler.formatter, JSONFormatter):
            handler.setLevel(level)
            return

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JSONFormatter())
    handler.setLevel(level)

    root_logger.addHandler(handler)
