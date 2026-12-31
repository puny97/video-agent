import pytest
from redis.exceptions import ConnectionError as RedisConnectionError

from app.api import dependencies
from app.core.security import create_refresh_token
from app.db.models.user import User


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
    return {"Authorization": f"Bearer {access_token}"}


def test_protected_endpoint_rejects_missing_token(client):
    response = client.get("/api/v1/videos/some-video-id/status")

    assert response.status_code == 401


def test_protected_endpoint_rejects_invalid_token(client):
    response = client.get(
        "/api/v1/videos/some-video-id/status",
        headers=auth_headers("invalid.jwt.token"),
    )

    assert response.status_code == 401


def test_protected_endpoint_rejects_refresh_token(client, test_user):
    refresh_token, _ = create_refresh_token(test_user.id)

    response = client.get(
        "/api/v1/videos/some-video-id/status",
        headers=auth_headers(refresh_token),
    )

    assert response.status_code == 401


def test_protected_endpoint_rejects_revoked_access_token(
    client,
    monkeypatch,
):
    tokens = register_and_login(client, "revoked@example.com")

    monkeypatch.setattr(
        dependencies,
        "is_access_token_revoked",
        lambda token_id: True,
    )

    response = client.get(
        "/api/v1/videos/some-video-id/status",
        headers=auth_headers(tokens["access_token"]),
    )

    assert response.status_code == 401


def test_protected_endpoint_returns_503_when_redis_is_unavailable(
    client,
    monkeypatch,
):
    tokens = register_and_login(client, "redis-error@example.com")

    def redis_failure(token_id):
        raise RedisConnectionError("Redis unavailable")

    monkeypatch.setattr(
        dependencies,
        "is_access_token_revoked",
        redis_failure,
    )

    response = client.get(
        "/api/v1/videos/some-video-id/status",
        headers=auth_headers(tokens["access_token"]),
    )

    assert response.status_code == 503


def test_inactive_user_cannot_access_protected_endpoint(
    client,
    db_session,
):
    tokens = register_and_login(client, "inactive@example.com")

    user = db_session.query(User).filter_by(email="inactive@example.com").first()

    user.is_active = False
    db_session.commit()

    response = client.get(
        "/api/v1/videos/some-video-id/status",
        headers=auth_headers(tokens["access_token"]),
    )

    assert response.status_code == 401


def test_refresh_token_rotation_and_replay_protection(client):
    tokens = register_and_login(client, "rotation@example.com")

    refresh_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )

    assert refresh_response.status_code == 200

    new_tokens = refresh_response.json()

    assert new_tokens["access_token"] != tokens["access_token"]
    assert new_tokens["refresh_token"] != tokens["refresh_token"]

    # The original refresh token must not work again.
    replay_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )

    assert replay_response.status_code == 401


def test_logout_revokes_refresh_token_and_access_token(
    client,
    monkeypatch,
):
    tokens = register_and_login(client, "logout@example.com")

    revoked_access_tokens = set()

    monkeypatch.setattr(
        "app.api.v1.endpoints.auth.revoke_access_token",
        lambda token_id, expires_in: revoked_access_tokens.add(token_id),
    )

    response = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": tokens["refresh_token"]},
        headers=auth_headers(tokens["access_token"]),
    )

    assert response.status_code == 204

    # Refresh token must no longer be reusable.
    refresh_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )

    assert refresh_response.status_code == 401

    # Extract the access token ID from the JWT payload indirectly
    # by checking the revocation function's recorded argument.
    assert len(revoked_access_tokens) == 1

    revoked_token_id = next(iter(revoked_access_tokens))

    monkeypatch.setattr(
        dependencies,
        "is_access_token_revoked",
        lambda token_id: token_id == revoked_token_id,
    )

    protected_response = client.get(
        "/api/v1/videos/some-video-id/status",
        headers=auth_headers(tokens["access_token"]),
    )

    assert protected_response.status_code == 401


def test_logout_rejects_refresh_token_belonging_to_another_user(client):
    user_one_tokens = register_and_login(client, "logout-one@example.com")
    user_two_tokens = register_and_login(client, "logout-two@example.com")

    response = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": user_two_tokens["refresh_token"]},
        headers=auth_headers(user_one_tokens["access_token"]),
    )

    assert response.status_code == 401
