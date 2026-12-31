import pytest
from fastapi import HTTPException
from redis.exceptions import RedisError

from app.core import rate_limit as rate_limit_module


class FakeRedis:
    def __init__(self, count: int, ttl: int = 60):
        self.count = count
        self.ttl = ttl
        self.last_key = None

    def eval(self, script, number_of_keys, key, window_seconds):
        self.last_key = key
        return [self.count, self.ttl]


def test_rate_limit_allows_request(monkeypatch):

    fake_redis = FakeRedis(count=3)

    monkeypatch.setattr(
        rate_limit_module,
        "get_rate_limit_redis",
        lambda: fake_redis,
    )

    rate_limit_module.check_rate_limit(
        key="rate-limit:test:user1",
        limit=5,
        window_seconds=60,
    )


def test_rate_limit_rejects_excess_requests(monkeypatch):

    fake_redis = FakeRedis(count=6, ttl=42)

    monkeypatch.setattr(
        rate_limit_module,
        "get_rate_limit_redis",
        lambda: fake_redis,
    )

    with pytest.raises(HTTPException) as exception:
        rate_limit_module.check_rate_limit(
            key="rate-limit:test:user1",
            limit=5,
            window_seconds=60,
        )

    assert exception.value.status_code == 429
    assert exception.value.headers is not None
    assert exception.value.headers["Retry-After"] == "42"


def test_rate_limit_uses_minimum_retry_after(monkeypatch):

    fake_redis = FakeRedis(count=6, ttl=-1)

    monkeypatch.setattr(
        rate_limit_module,
        "get_rate_limit_redis",
        lambda: fake_redis,
    )

    with pytest.raises(HTTPException) as exception:
        rate_limit_module.check_rate_limit(
            key="rate-limit:test:user1",
            limit=5,
            window_seconds=60,
        )

    assert exception.value.status_code == 429
    assert exception.value.headers is not None
    assert exception.value.headers["Retry-After"] == "1"


def test_rate_limit_fails_closed_when_redis_is_unavailable(monkeypatch):

    def raise_redis_error():
        raise RedisError("Redis unavailable")

    monkeypatch.setattr(
        rate_limit_module,
        "get_rate_limit_redis",
        raise_redis_error,
    )

    with pytest.raises(HTTPException) as exception:
        rate_limit_module.check_rate_limit(
            key="rate-limit:test:user1",
            limit=5,
            window_seconds=60,
        )

    assert exception.value.status_code == 503
