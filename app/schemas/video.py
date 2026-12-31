from typing import Any
from urllib.parse import urlsplit

from pydantic import BaseModel, Field, field_validator

from app.core.validators import extract_youtube_video_id

ALLOWED_YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
}


class VideoCreateRequest(BaseModel):
    source: str = Field(min_length=1, max_length=2048)
    language: str = Field(default="english", min_length=2, max_length=50)

    @field_validator("source")
    @classmethod
    def validate_source(cls, value: str) -> str:
        value = value.strip()

        try:
            parsed = urlsplit(value)
        except ValueError:
            raise ValueError("Invalid video URL")

        if parsed.scheme != "https":
            raise ValueError("Only HTTPS video URLs are allowed")

        if parsed.username or parsed.password:
            raise ValueError("URL credentials are not allowed")

        if parsed.port not in (None, 443):
            raise ValueError("Custom URL ports are not allowed")

        hostname = (parsed.hostname or "").lower()

        if hostname not in ALLOWED_YOUTUBE_HOSTS:
            raise ValueError("Only supported YouTube URLs are allowed")

        if not parsed.path or parsed.path == "/":
            raise ValueError("Invalid YouTube video URL")

        try:
            extract_youtube_video_id(value)
        except ValueError as exc:
            raise ValueError(str(exc)) from exc

        return value

    @field_validator("language")
    @classmethod
    def validate_language(cls, value: str) -> str:
        value = value.strip().lower()

        if not value:
            raise ValueError("Language cannot be empty")

        return value


class VideoJobResponse(BaseModel):
    video_id: str
    status: str
    message: str


class VideoStatusResponse(BaseModel):
    video_id: str
    status: str
    result: dict[str, Any] | None = None
    error: str | None = None


class VideoChatRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=2000,
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Question cannot be empty")

        return value


class VideoChatResponse(BaseModel):
    video_id: str
    question: str
    answer: str
