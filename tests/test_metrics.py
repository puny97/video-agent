import json
import logging

import pytest

from app.core.logging_config import JSONFormatter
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
