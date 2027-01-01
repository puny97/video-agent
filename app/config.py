from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Video AI Assistant"
    API_V1_PREFIX: str = "/api/v1"

    # development, testing, staging, production
    APP_ENV: Literal["development", "testing", "staging", "production"] = "development"

    DEBUG: bool = False

    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    TRUSTED_HOSTS: list[str] = [
        "localhost",
        "127.0.0.1",
        "testserver",
    ]

    DATABASE_URL: str
    REDIS_URL: str

    LOG_LEVEL: str = "INFO"

    JWT_SECRET_KEY: str = Field(min_length=32)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=15, gt=0, le=60)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("CORS_ORIGINS", "TRUSTED_HOSTS")
    @classmethod
    def remove_empty_values(cls, values: list[str]) -> list[str]:
        return [value.strip() for value in values if value.strip()]

    @field_validator("LOG_LEVEL")
    @classmethod
    def validate_log_level(cls, value: str) -> str:
        value = value.upper()

        allowed_levels = {
            "DEBUG",
            "INFO",
            "WARNING",
            "ERROR",
            "CRITICAL",
        }

        if value not in allowed_levels:
            raise ValueError("Invalid LOG_LEVEL")

        return value

    @model_validator(mode="after")
    def validate_environment(self):
        if self.APP_ENV == "production":
            if self.DEBUG:
                raise ValueError("DEBUG must be disabled in production")

            if "*" in self.CORS_ORIGINS:
                raise ValueError("Wildcard CORS is not allowed in production")

            if "*" in self.TRUSTED_HOSTS:
                raise ValueError("Wildcard trusted hosts are not allowed in production")

            if not self.CORS_ORIGINS:
                raise ValueError("Production CORS origins must be configured")

            if not self.TRUSTED_HOSTS:
                raise ValueError("Production trusted hosts must be configured")

            if self.JWT_SECRET_KEY.lower() in {
                "secret",
                "changeme",
                "your-secret-key",
                "development-secret",
            }:
                raise ValueError("A strong production JWT secret is required")

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
