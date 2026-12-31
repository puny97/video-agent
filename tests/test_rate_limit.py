import pytest
from fastapi import HTTPException
from redis.exceptions import ConnectionError

from app.core import rate_limit


class FakeRedis:
    def __init__(self, count: int, ttl: int = 30):
        self.count = count
        self.ttl = ttl
        self.last_key = None

    def eval(self, script, numkeys, key, window_seconds):
        self.last_key = key
        return self.count, self.ttl


def test_rate_limit_allows_request_under_limit(monkeypatch):
    fake_redis = FakeRedis(count=3)

    monkeypatch.setattr(
        rate_limit,
        "get_rate_limit_redis",
        lambda: fake_redis,
    )

    # Limit is 5; count is 3.
    rate_limit.check_rate_limit(
        key="test:rate-limit",
        limit=5,
        window_seconds=60,
    )


def test_rate_limit_rejects_request_over_limit(monkeypatch):
    fake_redis = FakeRedis(count=6, ttl=25)

    monkeypatch.setattr(
        rate_limit,
        "get_rate_limit_redis",
        lambda: fake_redis,
    )

    with pytest.raises(HTTPException) as exc_info:
        rate_limit.check_rate_limit(
            key="test:rate-limit",
            limit=5,
            window_seconds=60,
        )

    assert exc_info.value.status_code == 429
    assert exc_info.value.headers is not None
    assert exc_info.value.headers["Retry-After"] == "25"


def test_rate_limit_returns_503_when_redis_is_unavailable(monkeypatch):
    def redis_failure():
        raise ConnectionError("Redis unavailable")

    monkeypatch.setattr(
        rate_limit,
        "get_rate_limit_redis",
        redis_failure,
    )

    with pytest.raises(HTTPException) as exc_info:
        rate_limit.check_rate_limit(
            key="test:rate-limit",
            limit=5,
            window_seconds=60,
        )

    assert exc_info.value.status_code == 503
    assert exc_info.value.headers is not None
    assert exc_info.value.headers["Retry-After"] == "5"
