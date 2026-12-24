import pytest

from app.db.models.video import VideoJob
from app.worker import tasks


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
