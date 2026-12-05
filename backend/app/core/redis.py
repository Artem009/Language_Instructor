from redis.asyncio import Redis

from app.core.config import settings

# Один клієнт на весь застосунок (всередині пул з'єднань).
# decode_responses=True: значення приходять як str, а не bytes.
redis_client: Redis = Redis.from_url(settings.redis_url, decode_responses=True)


async def get_redis() -> Redis:
    """FastAPI-залежність: спільний клієнт Redis."""
    return redis_client


# Префікс усіх ключів проєкту (LI = Language Instructor): li:<сутність>:<id>
KEY_PREFIX = "li"
