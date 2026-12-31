from app.api.v1.endpoints import videos
from app.core.security import hash_password
from app.db.models.user import User
from app.db.models.video import VideoJob


def register_and_login(client, email: str) -> dict:

    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
        },
    )

    assert register_response.status_code == 201

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "StrongPassword123!",
        },
    )

    assert login_response.status_code == 200

    return login_response.json()


def auth_headers(access_token: str) -> dict:
    return {
        "Authorization": f"Bearer {access_token}",
    }


def test_create_video_requires_authentication(client):

    response = client.post(
        "/api/v1/videos",
        json={
            "source": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "language": "english",
        },
    )

    assert response.status_code == 401


def test_create_video_queues_job(
    client,
    db_session,
    monkeypatch,
):

    tokens = register_and_login(client, "user1@example.com")

    monkeypatch.setattr(
        videos.process_video_task,
        "delay",
        lambda *args: None,
    )

    response = client.post(
        "/api/v1/videos",
        json={
            "source": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "language": "english",
        },
        headers=auth_headers(tokens["access_token"]),
    )

    assert response.status_code == 202

    data = response.json()

    assert data["status"] == "queued"
    assert data["video_id"]

    job = db_session.get(VideoJob, data["video_id"])

    assert job is not None
    assert job.status == "queued"

    user = db_session.query(User).filter_by(email="user1@example.com").first()

    assert job.user_id == user.id


def test_create_video_when_queue_unavailable(
    client,
    db_session,
    monkeypatch,
):

    tokens = register_and_login(client, "user2@example.com")

    def fail_to_enqueue(*args):
        raise RuntimeError("Redis Unavailable")

    monkeypatch.setattr(
        videos.process_video_task,
        "delay",
        fail_to_enqueue,
    )

    response = client.post(
        "/api/v1/videos",
        json={
            "source": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "language": "english",
        },
        headers=auth_headers(tokens["access_token"]),
    )

    assert response.status_code == 503

    job = db_session.query(VideoJob).first()

    assert job is not None
    assert job.status == "failed"
    assert job.user_id is not None


def test_user_can_get_own_video_status(client, db_session):

    tokens = register_and_login(client, "owner@example.com")

    user = db_session.query(User).filter_by(email="owner@example.com").first()

    job = VideoJob(
        user_id=user.id,
        source="https://youtube.com/watch?v=example",
        language="english",
        status="completed",
        result={"title": "Python Tutorial"},
    )

    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)

    response = client.get(
        f"/api/v1/videos/{job.id}/status",
        headers=auth_headers(tokens["access_token"]),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert response.json()["result"]["title"] == "Python Tutorial"


def test_user_cannot_get_another_users_video_status(
    client,
    db_session,
):

    owner_tokens = register_and_login(client, "owner2@example.com")
    attacker_tokens = register_and_login(client, "attacker@example.com")

    owner = db_session.query(User).filter_by(email="owner2@example.com").first()

    job = VideoJob(
        user_id=owner.id,
        source="https://youtube.com/watch?v=example",
        language="english",
        status="completed",
        result={"title": "Private video"},
    )

    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)

    response = client.get(
        f"/api/v1/videos/{job.id}/status",
        headers=auth_headers(attacker_tokens["access_token"]),
    )

    assert response.status_code == 404


def test_get_video_status_requires_authentication(
    client,
    db_session,
):

    user = User(
        email="noauth@example.com",
        hashed_password=hash_password("StrongPassword123!"),
    )

    db_session.add(user)
    db_session.commit()

    job = VideoJob(
        user_id=user.id,
        source="https://youtube.com/watch?v=example",
        language="english",
        status="completed",
    )

    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)

    response = client.get(
        f"/api/v1/videos/{job.id}/status",
    )

    assert response.status_code == 401


def test_user_cannot_chat_with_another_users_video(
    client,
    db_session,
    monkeypatch,
):

    owner_tokens = register_and_login(client, "chatowner@example.com")
    attacker_tokens = register_and_login(client, "chatattacker@example.com")

    owner = db_session.query(User).filter_by(email="chatowner@example.com").first()

    job = VideoJob(
        user_id=owner.id,
        source="https://youtube.com/watch?v=example",
        language="english",
        status="completed",
    )

    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)

    # If ownership checking fails, this mock would otherwise be called.
    monkeypatch.setattr(
        videos,
        "load_rag_chain",
        lambda video_id: (_ for _ in ()).throw(
            AssertionError("RAG should not be called for another user's video")
        ),
    )

    response = client.post(
        f"/api/v1/videos/{job.id}/chat",
        json={"question": "What was discussed?"},
        headers=auth_headers(attacker_tokens["access_token"]),
    )

    assert response.status_code == 404


def test_chat_with_unknown_video(client):

    tokens = register_and_login(client, "unknownchat@example.com")

    response = client.post(
        "/api/v1/videos/unknown-id/chat",
        json={"question": "What was discussed?"},
        headers=auth_headers(tokens["access_token"]),
    )

    assert response.status_code == 404


def test_create_video_rejects_non_youtube_url(client):
    tokens = register_and_login(client, "invalid-url@example.com")

    response = client.post(
        "/api/v1/videos",
        json={
            "source": "https://example.com/video",
            "language": "english",
        },
        headers=auth_headers(tokens["access_token"]),
    )

    assert response.status_code == 422


def test_create_video_rejects_invalid_youtube_video_id(client):
    tokens = register_and_login(client, "invalid-id@example.com")

    response = client.post(
        "/api/v1/videos",
        json={
            "source": "https://youtube.com/watch?v=example",
            "language": "english",
        },
        headers=auth_headers(tokens["access_token"]),
    )

    assert response.status_code == 422


def test_chat_rejects_empty_question(client):
    tokens = register_and_login(client, "empty-question@example.com")

    response = client.post(
        "/api/v1/videos/some-video-id/chat",
        json={"question": "   "},
        headers=auth_headers(tokens["access_token"]),
    )

    assert response.status_code == 422


def test_chat_requires_authentication(client):
    response = client.post(
        "/api/v1/videos/some-video-id/chat",
        json={"question": "What is this video about?"},
    )

    assert response.status_code == 401
