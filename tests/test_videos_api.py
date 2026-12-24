from app.api.v1.endpoints import videos
from app.db.models.video import VideoJob


def test_create_video_queues_job(client, db_session, monkeypatch):
    monkeypatch.setattr(videos.process_video_task, "delay", lambda *args: None)

    response = client.post(
        "api/v1/videos",
        json={"source": "https://youtube.com/watch?v=example", "language": "english"},
    )

    assert response.status_code == 202

    data = response.json()

    assert data["status"] == "queued"
    assert data["video_id"]

    job = db_session.get(VideoJob, data["video_id"])

    assert job is not None
    assert job.status == "queued"


def test_create_video_when_redis_unavailable(client, db_session, monkeypatch):

    def fail_to_enqueue(*args):
        raise RuntimeError("Redis Unavailable")

    monkeypatch.setattr(videos.process_video_task, "delay", fail_to_enqueue)

    response = client.post(
        "api/v1/videos",
        json={"source": "https://youtube.com/watch?v=example", "language": "english"},
    )

    assert response.status_code == 503

    job = db_session.query(VideoJob).first()

    assert job is not None
    assert job.status == "failed"


def test_get_video_status(client, db_session):
    job = VideoJob(
        source="https://youtube.com/watch?v=example",
        language="english",
        status="completed",
        result={"title": "Python Tutorial"},
    )

    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)

    response = client.get(f"/api/v1/videos/{job.id}/status")

    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert response.json()["result"]["title"] == "Python Tutorial"


def test_get_unknown_video_status(client):
    response = client.get("/api/v1/videos/unknown-id/status")

    assert response.status_code == 404


def test_chat_with_video_not_found(client):
    response = client.post(
        "/api/v1/videos/unknown-id/chat",
        json={"question": "What was discussed?"},
    )

    assert response.status_code == 404
