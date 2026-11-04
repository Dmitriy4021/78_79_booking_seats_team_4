from redis.asyncio import Redis

from core.settings import settings


def create_redis() -> Redis:
    """Create a Redis client."""
    return Redis.from_url(
        settings.redis_url,
        password=settings.redis_password,
        decode_responses=True,
        max_connections=settings.redis_max_connections,
    )
