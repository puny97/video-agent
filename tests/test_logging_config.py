import json
import logging

from app.core.logging_config import (
    JSONFormatter,
    log_context,
)


def test_json_formatter_outputs_structured_log():
    formatter = JSONFormatter()

    record = logging.LogRecord(
        name="app.worker.tasks",
        level=logging.INFO,
        pathname="tasks.py",
        lineno=25,
        msg="Starting video processing: %s",
        args=("video-123",),
        exc_info=None,
    )

    output = formatter.format(record)
    log_data = json.loads(output)

    assert log_data["level"] == "INFO"
    assert log_data["logger"] == "app.worker.tasks"
    assert log_data["message"] == "Starting video processing: video-123"
    assert log_data["module"] == "tasks"
    assert log_data["line"] == 25
    assert "timestamp" in log_data


def test_json_formatter_includes_exception():
    formatter = JSONFormatter()

    try:
        raise ValueError("Test exception")
    except ValueError:
        import sys

        exc_info = sys.exc_info()

    record = logging.LogRecord(
        name="app.services",
        level=logging.ERROR,
        pathname="service.py",
        lineno=10,
        msg="Processing failed",
        args=(),
        exc_info=exc_info,
    )

    output = formatter.format(record)
    log_data = json.loads(output)

    assert log_data["level"] == "ERROR"
    assert "Test exception" in log_data["exception"]


def test_log_context_includes_request_and_video_ids():
    formatter = JSONFormatter()

    record = logging.LogRecord(
        name="app.worker.tasks",
        level=logging.INFO,
        pathname="tasks.py",
        lineno=25,
        msg="Processing video",
        args=(),
        exc_info=None,
    )

    with log_context(
        request_id="request-123",
        video_id="video-456",
    ):
        output = formatter.format(record)

    log_data = json.loads(output)

    assert log_data["request_id"] == "request-123"
    assert log_data["video_id"] == "video-456"


def test_log_context_does_not_leak_between_contexts():
    formatter = JSONFormatter()

    record = logging.LogRecord(
        name="app.worker.tasks",
        level=logging.INFO,
        pathname="tasks.py",
        lineno=25,
        msg="Processing video",
        args=(),
        exc_info=None,
    )

    with log_context(video_id="video-123"):
        first = json.loads(formatter.format(record))

    second = json.loads(formatter.format(record))

    assert first["video_id"] == "video-123"
    assert "video_id" not in second
