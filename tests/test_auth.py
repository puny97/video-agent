from app.db.models.refresh_token import RefreshToken
from app.db.models.user import User


def register_user(client, email="test@example.com"):

    return client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
        },
    )


def login_user(client, email="test@example.com"):

    return client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "StrongPassword123!",
        },
    )


def test_register_user(client, db_session):

    response = register_user(client)

    assert response.status_code == 201
    assert response.json()["email"] == "test@example.com"

    user = db_session.query(User).filter_by(email="test@example.com").first()

    assert user is not None
    assert user.hashed_password != "StrongPassword123!"


def test_register_duplicate_email(client):

    first = register_user(client)
    second = register_user(client)

    assert first.status_code == 201
    assert second.status_code == 409


def test_login_user(client):

    register_user(client)

    response = login_user(client)

    assert response.status_code == 200

    data = response.json()

    assert data["access_token"]
    assert data["refresh_token"]
    assert data["token_type"].lower() == "bearer"


def test_login_with_invalid_password(client):

    register_user(client)

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401


def test_refresh_token_rotation(client, db_session):

    register_user(client)

    login_response = login_user(client)

    old_refresh_token = login_response.json()["refresh_token"]

    refresh_response = client.post(
        "/api/v1/auth/refresh",
        json={
            "refresh_token": old_refresh_token,
        },
    )

    assert refresh_response.status_code == 200

    new_tokens = refresh_response.json()

    assert new_tokens["access_token"]
    assert new_tokens["refresh_token"]

    assert new_tokens["refresh_token"] != old_refresh_token

    # The old refresh token must not be reusable.
    second_refresh_response = client.post(
        "/api/v1/auth/refresh",
        json={
            "refresh_token": old_refresh_token,
        },
    )

    assert second_refresh_response.status_code == 401


def test_logout_revokes_refresh_token(
    client,
    db_session,
    monkeypatch,
):

    # The actual endpoint imports revoke_access_token directly.
    monkeypatch.setattr(
        "app.api.v1.endpoints.auth.revoke_access_token",
        lambda *args, **kwargs: None,
    )

    register_user(client)

    login_response = login_user(client)
    tokens = login_response.json()

    logout_response = client.post(
        "/api/v1/auth/logout",
        json={
            "refresh_token": tokens["refresh_token"],
        },
        headers={
            "Authorization": f"Bearer {tokens['access_token']}",
        },
    )

    assert logout_response.status_code == 204

    # The refresh token must no longer be usable.
    refresh_response = client.post(
        "/api/v1/auth/refresh",
        json={
            "refresh_token": tokens["refresh_token"],
        },
    )

    assert refresh_response.status_code == 401


def test_logout_rejects_tokens_from_different_users(
    client,
    monkeypatch,
):

    monkeypatch.setattr(
        "app.api.v1.endpoints.auth.revoke_access_token",
        lambda *args, **kwargs: None,
    )

    register_user(client, "first@example.com")
    register_user(client, "second@example.com")

    first_tokens = login_user(client, "first@example.com").json()
    second_tokens = login_user(client, "second@example.com").json()

    response = client.post(
        "/api/v1/auth/logout",
        json={
            "refresh_token": second_tokens["refresh_token"],
        },
        headers={
            "Authorization": f"Bearer {first_tokens['access_token']}",
        },
    )

    assert response.status_code == 401
