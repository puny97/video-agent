import pytest
from pydantic import ValidationError

from app.core.validators import extract_youtube_video_id
from app.schemas.video import VideoCreateRequest

VALID_VIDEO_ID = "abcdefghijk"


@pytest.mark.parametrize(
    "url",
    [
        f"https://www.youtube.com/watch?v={VALID_VIDEO_ID}",
        f"https://youtu.be/{VALID_VIDEO_ID}",
        f"https://www.youtube.com/shorts/{VALID_VIDEO_ID}",
        f"https://www.youtube.com/embed/{VALID_VIDEO_ID}",
    ],
)
def test_valid_youtube_urls(url: str):
    request = VideoCreateRequest(source=url)

    assert request.source == url


@pytest.mark.parametrize(
    "url",
    [
        "http://www.youtube.com/watch?v=abcdefghijk",
        "https://evil.com/watch?v=abcdefghijk",
        "https://youtube.com.evil.com/watch?v=abcdefghijk",
        "https://127.0.0.1/admin",
        "https://localhost:8000/test",
        "https://user:password@youtube.com/watch?v=abcdefghijk",
        "not-a-url",
        "https://youtube.com/",
    ],
)
def test_invalid_video_urls(url: str):
    with pytest.raises(ValidationError):
        VideoCreateRequest(source=url)


def test_extract_youtube_video_id():
    url = f"https://www.youtube.com/watch?v={VALID_VIDEO_ID}"

    result = extract_youtube_video_id(url)

    assert result == VALID_VIDEO_ID


def test_invalid_youtube_video_id():
    with pytest.raises(ValueError):
        extract_youtube_video_id("https://www.youtube.com/watch?v=invalid")


def test_language_is_normalized():
    request = VideoCreateRequest(
        source=f"https://youtu.be/{VALID_VIDEO_ID}",
        language=" English ",
    )

    assert request.language == "english"


def test_empty_chat_question_is_rejected():
    from app.schemas.video import VideoChatRequest

    with pytest.raises(ValidationError):
        VideoChatRequest(question="   ")
