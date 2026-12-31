import hashlib
import logging
from collections.abc import Callable

import redis
from fastapi import HTTPException, Request, status
from redis.exceptions import RedisError

from app.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()

_redis_client: redis.Redis | None = None


def get_rate_limit_redis() -> redis.Redis:
    """
    Return a shared Redis client.

    The client uses the existing Redis instance used by Celery.
    """
    global _redis_client

    if _redis_client is None:
        _redis_client = redis.Redis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
            health_check_interval=30,
        )

    return _redis_client


# INCR and EXPIRE must happen atomically.
# Otherwise, concurrent requests could create an incorrect window.
RATE_LIMIT_SCRIPT = """
local current = redis.call("INCR", KEYS[1])

if current == 1 then
    redis.call("EXPIRE", KEYS[1], ARGV[1])
end

local ttl = redis.call("TTL", KEYS[1])

return {current, ttl}
"""


def check_rate_limit(
    key: str,
    limit: int,
    window_seconds: int,
) -> None:
    """
    Check whether a request is allowed.

    Raises HTTP 429 when the request limit is exceeded.
    Raises HTTP 503 if Redis is unavailable.
    """
    try:
        redis_client = get_rate_limit_redis()

        count, ttl = redis_client.eval(
            RATE_LIMIT_SCRIPT,
            1,
            key,
            window_seconds,
        )

        if int(count) > limit:
            retry_after = max(int(ttl), 1)

            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please try again later.",
                headers={"Retry-After": str(retry_after)},
            )

    except HTTPException:
        raise

    except RedisError:
        logger.exception("Redis rate limiter is unavailable")

        # Fail closed: do not allow unlimited requests
        # when the rate limiter cannot check the request.
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Request protection is temporarily unavailable.",
            headers={"Retry-After": "5"},
        )


def rate_limit(
    scope: str,
    limit: int,
    window_seconds: int,
) -> Callable:
    """
    Create a reusable FastAPI rate-limit dependency.

    Limits are applied per client IP and per endpoint scope.
    """

    def dependency(request: Request) -> None:
        client_ip = request.client.host if request.client else "unknown"

        # Hash the IP to avoid storing raw IP addresses in Redis keys.
        identity = hashlib.sha256(client_ip.encode("utf-8")).hexdigest()

        key = f"rate-limit:{scope}:{identity}"

        check_rate_limit(
            key=key,
            limit=limit,
            window_seconds=window_seconds,
        )

    return dependency
