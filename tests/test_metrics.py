import json
import logging

import pytest

from app.core.logging_config import JSONFormatter, log_context
from app.core.metrics import track_duration


def test_track_duration_logs_success(caplog):
    with caplog.at_level(logging.INFO), track_duration("transcription"):
        pass

    assert len(caplog.records) == 1

    record = caplog.records[0]

    assert record.operation == "transcription"
    assert record.status == "success"
    assert record.duration_seconds >= 0


def test_track_duration_logs_failure(caplog):
    with (
        caplog.at_level(logging.INFO),
        pytest.raises(ValueError),
        track_duration("transcription"),
    ):
        raise ValueError("Transcription failed")

    assert len(caplog.records) == 1

    record = caplog.records[0]

    assert record.operation == "transcription"
    assert record.status == "failed"
    assert record.duration_seconds >= 0


def test_metrics_are_included_in_json_logs():
    formatter = JSONFormatter()

    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=10,
        msg="Operation completed",
        args=(),
        exc_info=None,
    )

    record.operation = "transcription"
    record.duration_seconds = 12.45
    record.status = "success"

    output = formatter.format(record)
    log_data = json.loads(output)

    assert log_data["operation"] == "transcription"
    assert log_data["duration_seconds"] == 12.45
    assert log_data["status"] == "success"


def test_video_id_is_included_in_json_logs():
    formatter = JSONFormatter()

    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=10,
        msg="Video processing completed",
        args=(),
        exc_info=None,
    )

    with log_context(video_id="video-123"):
        output = formatter.format(record)

    log_data = json.loads(output)

    assert log_data["video_id"] == "video-123"


def test_request_id_is_included_in_json_logs():
    formatter = JSONFormatter()

    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=10,
        msg="Request completed",
        args=(),
        exc_info=None,
    )

    with log_context(request_id="request-123"):
        output = formatter.format(record)

    log_data = json.loads(output)

    assert log_data["request_id"] == "request-123"


def test_log_context_does_not_leak_between_operations():
    formatter = JSONFormatter()

    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=10,
        msg="Test event",
        args=(),
        exc_info=None,
    )

    with log_context(video_id="video-123"):
        first_output = formatter.format(record)

    second_output = formatter.format(record)

    first_log = json.loads(first_output)
    second_log = json.loads(second_output)

    assert first_log["video_id"] == "video-123"
    assert "video_id" not in second_log
