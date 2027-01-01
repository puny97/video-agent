import pytest
from pydantic import ValidationError

from app.config import Settings


def create_settings(**overrides):
    defaults = {
        "DATABASE_URL": "postgresql+psycopg://user:password@localhost:5432/test_db",
        "REDIS_URL": "redis://localhost:6379/15",
        "JWT_SECRET_KEY": "test-secret-key-that-is-at-least-32-characters-long",
    }

    defaults.update(overrides)

    return Settings(_env_file=None, **defaults)


def test_development_settings_are_valid():
    settings = create_settings()

    assert settings.APP_ENV == "development"
    assert settings.DEBUG is False
    assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 15
    assert settings.CORS_ORIGINS == ["http://localhost:3000"]


def test_production_settings_are_valid():
    settings = create_settings(
        APP_ENV="production",
        DEBUG=False,
        CORS_ORIGINS=["https://example.com"],
        TRUSTED_HOSTS=["api.example.com"],
    )

    assert settings.APP_ENV == "production"


def test_production_rejects_debug_mode():
    with pytest.raises(ValidationError):
        create_settings(
            APP_ENV="production",
            DEBUG=True,
            CORS_ORIGINS=["https://example.com"],
            TRUSTED_HOSTS=["api.example.com"],
        )


def test_production_rejects_wildcard_cors():
    with pytest.raises(ValidationError):
        create_settings(
            APP_ENV="production",
            CORS_ORIGINS=["*"],
            TRUSTED_HOSTS=["api.example.com"],
        )


def test_production_rejects_wildcard_trusted_hosts():
    with pytest.raises(ValidationError):
        create_settings(
            APP_ENV="production",
            CORS_ORIGINS=["https://example.com"],
            TRUSTED_HOSTS=["*"],
        )


def test_production_requires_cors_origins():
    with pytest.raises(ValidationError):
        create_settings(
            APP_ENV="production",
            CORS_ORIGINS=[],
            TRUSTED_HOSTS=["api.example.com"],
        )


def test_jwt_secret_must_be_at_least_32_characters():
    with pytest.raises(ValidationError):
        create_settings(JWT_SECRET_KEY="too-short")


def test_access_token_expiry_must_be_positive():
    with pytest.raises(ValidationError):
        create_settings(ACCESS_TOKEN_EXPIRE_MINUTES=0)


def test_invalid_log_level_is_rejected():
    with pytest.raises(ValidationError):
        create_settings(LOG_LEVEL="INVALID")
