from unittest.mock import Mock

import pytest

from app.db.models.video import VideoJob
from app.services.exceptions import PermanentProcessingError, TransientProcessingError
from app.worker import tasks
from app.worker.tasks import process_video_task
from core.vector_store import generate_chunk_id


def create_job(db_session):
    job = VideoJob(
        source="https://youtube.com/watch?v=example",
        language="english",
        status="queued",
    )

    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)

    return job


def test_video_worker_success(
    db_session,
    monkeypatch,
):
    job = create_job(db_session)

    monkeypatch.setattr(
        tasks,
        "sessionLocal",
        lambda: db_session,
    )

    monkeypatch.setattr(
        tasks,
        "run_video_pipeline",
        lambda **kwargs: {
            "title": "Python Tutorial",
            "transcript": "Python is a programming language.",
            "rag_chain": object(),
        },
    )

    tasks.process_video_task.run(
        job.id,
        job.source,
        job.language,
    )

    db_session.expire_all()
    updated_job = db_session.get(VideoJob, job.id)

    assert updated_job.status == "completed"
    assert updated_job.result["title"] == "Python Tutorial"
    assert "rag_chain" not in updated_job.result
    assert updated_job.error is None


def test_video_worker_failure(
    db_session,
    monkeypatch,
):
    job = create_job(db_session)

    monkeypatch.setattr(
        tasks,
        "sessionLocal",
        lambda: db_session,
    )

    def fail_pipeline(**kwargs):
        raise RuntimeError("Transcription failed")

    monkeypatch.setattr(
        tasks,
        "run_video_pipeline",
        fail_pipeline,
    )

    with pytest.raises(RuntimeError):
        tasks.process_video_task.run(
            job.id,
            job.source,
            job.language,
        )

    db_session.expire_all()
    updated_job = db_session.get(VideoJob, job.id)

    assert updated_job.status == "failed"
    assert updated_job.error is not None


def test_permanent_error_marks_job_failed(
    db_session,
    monkeypatch,
):
    # Arrange
    video_id = "permanent-error-test"

    job = VideoJob(
        id=video_id,
        source="invalid-source",
        language="english",
        status="queued",
    )

    db_session.add(job)
    db_session.commit()

    monkeypatch.setattr(
        "app.worker.tasks.sessionLocal",
        lambda: db_session,
    )

    def mock_pipeline(**kwargs):
        raise PermanentProcessingError("Invalid video URL")

    monkeypatch.setattr(
        "app.worker.tasks.run_video_pipeline",
        mock_pipeline,
    )

    # Act
    result = process_video_task.apply(
        args=[video_id, "invalid-source", "english"],
        throw=False,
    )

    # Assert
    assert result.failed()

    updated_job = db_session.get(VideoJob, video_id)

    assert updated_job is not None
    assert updated_job.status == "failed"
    assert "invalid request" in updated_job.error.lower()


def test_retry_exhaustion_marks_job_failed(
    db_session,
    monkeypatch,
):
    # Arrange
    video_id = "retry-exhaustion-test"

    job = VideoJob(
        id=video_id,
        source="https://youtube.com/watch?v=test",
        language="english",
        status="queued",
    )

    db_session.add(job)
    db_session.commit()

    monkeypatch.setattr(
        "app.worker.tasks.sessionLocal",
        lambda: db_session,
    )

    def mock_pipeline(**kwargs):
        raise TransientProcessingError("API timeout")

    monkeypatch.setattr(
        "app.worker.tasks.run_video_pipeline",
        mock_pipeline,
    )

    # Act: retries=3 means all retries have already been used.
    result = process_video_task.apply(
        args=[video_id, job.source, "english"],
        retries=3,
        throw=False,
    )

    # Assert
    assert result.failed()

    updated_job = db_session.get(VideoJob, video_id)

    assert updated_job is not None
    assert updated_job.status == "failed"
    assert "multiple attempts" in updated_job.error.lower()


def test_video_job_recovers_after_transient_failure(
    db_session,
    monkeypatch,
):
    video_id = "retry-recovery-test"

    job = VideoJob(
        id=video_id,
        source="https://youtube.com/watch?v=test",
        language="english",
        status="queued",
    )

    db_session.add(job)
    db_session.commit()

    monkeypatch.setattr(
        "app.worker.tasks.sessionLocal",
        lambda: db_session,
    )

    # First attempt fails temporarily.
    def mock_pipeline(**kwargs):
        raise TransientProcessingError("Temporary API timeout")

    monkeypatch.setattr(
        "app.worker.tasks.run_video_pipeline",
        mock_pipeline,
    )

    # Prevent Celery from actually executing the retry.
    retry_mock = Mock(side_effect=Exception("Retry scheduled"))

    monkeypatch.setattr(
        process_video_task,
        "retry",
        retry_mock,
    )

    # Execute first attempt.
    result = process_video_task.apply(
        args=[video_id, job.source, job.language],
        retries=0,
        throw=False,
    )

    # Verify retry was requested.
    assert retry_mock.call_count == 1

    retry_kwargs = retry_mock.call_args.kwargs

    assert retry_kwargs["countdown"] == 2
    assert isinstance(
        retry_kwargs["exc"],
        TransientProcessingError,
    )

    updated_job = db_session.get(VideoJob, video_id)

    assert updated_job is not None
    assert updated_job.status == "retrying"

    # Now simulate the next attempt succeeding.
    def successful_pipeline(**kwargs):
        return {
            "title": "Test video",
            "transcript": "Test transcript",
            "summary": "Test summary",
            "action_items": [],
            "decisions": [],
            "questions": [],
        }

    monkeypatch.setattr(
        "app.worker.tasks.run_video_pipeline",
        successful_pipeline,
    )

    second_result = process_video_task.apply(
        args=[video_id, job.source, job.language],
        retries=1,
        throw=False,
    )

    assert second_result.successful()

    updated_job = db_session.get(VideoJob, video_id)

    assert updated_job is not None
    assert updated_job.status == "completed"
    assert updated_job.result["title"] == "Test video"
    assert updated_job.error is None


def test_retry_generates_same_chunk_ids():
    video_id = "video-retry-test"

    # IDs generated during the first processing attempt.
    first_attempt_ids = [generate_chunk_id(video_id, index) for index in range(3)]

    # IDs generated when Celery retries the same video.
    retry_attempt_ids = [generate_chunk_id(video_id, index) for index in range(3)]

    assert first_attempt_ids == retry_attempt_ids
    assert len(set(first_attempt_ids)) == 3
