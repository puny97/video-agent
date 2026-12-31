import redis

from app.config import get_settings

settings = get_settings()

redis_client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)


def revoke_access_token(token_id: str, expires_in: int) -> None:
    """Store a revoked access-token ID until its expiration"""

    redis_client.set(f"revoked_access_token: {token_id}", "1", ex=expires_in)


def is_access_token_revoked(token_id: str) -> bool:
    """Check whether an access token has been revoked"""

    return redis_client.exists(f"revoked_access_token:{token_id}") == 1
