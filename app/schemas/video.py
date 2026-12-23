from typing import Any

from pydantic import BaseModel, Field


class VideoCreateRequest(BaseModel):
    source: str = Field(min_length=1)
    language: str = "english"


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
    question: str = Field(min_length=1, max_length=2000)


class VideoChatResponse(BaseModel):
    video_id: str
    question: str
    answer: str
