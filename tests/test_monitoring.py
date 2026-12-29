import json
import logging
from types import SimpleNamespace

import pytest

from app.core.logging_config import JSONFormatter, log_context
from app.worker import monitoring


@pytest.fixture
def fake_task():
    """Create a lightweight Celery task object for testing."""

    request = SimpleNamespace(
        retries=0,
        delivery_info={"routing_key": "celery"},
    )

    return SimpleNamespace(request=request)


def test_get_video_id_from_kwargs():
    video_id = monitoring.get_video_id(
        args=(),
        kwargs={"video_id": "video-123"},
    )

    assert video_id == "video-123"


def test_get_video_id_from_args():
    video_id = monitoring.get_video_id(
        args=("video-123", "https://example.com/video"),
        kwargs={},
    )

    assert video_id == "video-123"


def test_get_video_id_returns_none_when_missing():
    video_id = monitoring.get_video_id(
        args=(),
        kwargs={},
    )

    assert video_id is None


def test_get_task_queue(fake_task):
    queue = monitoring.get_task_queue(fake_task)

    assert queue == "celery"


def test_task_started_logs_event(
    caplog,
    fake_task,
    monkeypatch,
):
    monkeypatch.setattr(
        monitoring,
        "perf_counter",
        lambda: 100.0,
    )

    with caplog.at_level(logging.INFO):
        monitoring.on_task_started(
            sender=SimpleNamespace(name="video_agent.process_video"),
            task_id="task-123",
            task=fake_task,
            args=("video-123",),
            kwargs={},
        )

    assert len(caplog.records) == 1

    record = caplog.records[0]

    assert record.message == "Celery task started"
    assert record.task_id == "task-123"
    assert record.task_name == "video_agent.process_video"
    assert record.task_status == "started"
    assert record.retry_count == 0
    assert record.queue == "celery"


def test_task_finished_logs_duration(
    caplog,
    fake_task,
    monkeypatch,
):
    # Simulate task starting at 100 seconds.
    monkeypatch.setattr(
        monitoring,
        "perf_counter",
        lambda: 100.0,
    )

    monitoring._task_start_times["task-456"] = 100.0

    # Simulate task finishing at 142.5 seconds.
    monkeypatch.setattr(
        monitoring,
        "perf_counter",
        lambda: 142.5,
    )

    with caplog.at_level(logging.INFO):
        monitoring.on_task_finished(
            sender=SimpleNamespace(name="video_agent.process_video"),
            task_id="task-456",
            task=fake_task,
            args=("video-456",),
            kwargs={},
            state="SUCCESS",
        )

    assert len(caplog.records) == 1

    record = caplog.records[0]

    assert record.message == "Celery task finished"
    assert record.task_id == "task-456"
    assert record.task_status == "SUCCESS"
    assert record.duration_seconds == 42.5

    # Verify that the start time was cleaned up.
    assert "task-456" not in monitoring._task_start_times


def test_task_finished_without_start_time(
    caplog,
    fake_task,
):
    with caplog.at_level(logging.INFO):
        monitoring.on_task_finished(
            sender=SimpleNamespace(name="video_agent.process_video"),
            task_id="task-789",
            task=fake_task,
            args=("video-789",),
            kwargs={},
            state="SUCCESS",
        )

    record = caplog.records[0]

    assert record.duration_seconds is None
    assert record.task_status == "SUCCESS"


def test_task_retry_logs_event(caplog):
    request = SimpleNamespace(
        id="task-retry-123",
        args=("video-retry-123",),
        kwargs={},
        retries=1,
    )

    with caplog.at_level(logging.WARNING):
        monitoring.on_task_retry(
            sender=SimpleNamespace(name="video_agent.process_video"),
            request=request,
            reason=Exception("Temporary LLM API failure"),
        )

    assert len(caplog.records) == 1

    record = caplog.records[0]

    assert record.message == "Celery task retry scheduled"
    assert record.task_id == "task-retry-123"
    assert record.task_status == "retrying"
    assert record.retry_count == 1
    assert record.retry_reason == "Temporary LLM API failure"


def test_task_failure_logs_event(
    caplog,
    fake_task,
):
    exception = ValueError("LLM API request failed")

    with caplog.at_level(logging.ERROR):
        monitoring.on_task_failure(
            sender=SimpleNamespace(
                name="video_agent.process_video",
                request=fake_task.request,
            ),
            task_id="task-failed-123",
            exception=exception,
            args=("video-failed-123",),
            kwargs={},
        )

    assert len(caplog.records) == 1

    record = caplog.records[0]

    assert record.message == "Celery task failed"
    assert record.task_id == "task-failed-123"
    assert record.task_status == "failed"
    assert record.error == "LLM API request failed"


def test_task_started_without_task_id_does_not_log(caplog):
    with caplog.at_level(logging.INFO):
        monitoring.on_task_started(
            sender=SimpleNamespace(name="video_agent.process_video"),
            task_id=None,
        )

    assert len(caplog.records) == 0


def test_celery_fields_are_included_in_json_logs():
    formatter = JSONFormatter()

    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=10,
        msg="Celery task started",
        args=(),
        exc_info=None,
    )

    record.task_id = "task-123"
    record.task_name = "video_agent.process_video"
    record.task_status = "started"
    record.retry_count = 0
    record.queue = "celery"

    with log_context(video_id="video-123"):
        output = formatter.format(record)

    log_data = json.loads(output)

    assert log_data["task_id"] == "task-123"
    assert log_data["task_name"] == "video_agent.process_video"
    assert log_data["task_status"] == "started"
    assert log_data["retry_count"] == 0
    assert log_data["queue"] == "celery"
    assert log_data["video_id"] == "video-123"
