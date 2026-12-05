from datetime import timedelta

from redis.asyncio import Redis

from app.core.config import settings
from app.core.redis import KEY_PREFIX
from app.modules.users.schemas import UserRead


class UserRedisRepository:
    """Кеш користувачів у Redis: li:user:{user_id} -> UserRead (без пароля).
    TTL = строк життя сесії (SESSION_TTL_DAYS)."""

    def __init__(self, redis: Redis) -> None:
        self.redis = redis

    @staticmethod
    def _key(user_id: int) -> str:
        return f"{KEY_PREFIX}:user:{user_id}"

    async def set(self, *, user: UserRead) -> None:
        await self.redis.set(
            self._key(user.id),
            user.model_dump_json(),
            ex=timedelta(days=settings.session_ttl_days),
        )

    async def get(self, *, user_id: int) -> UserRead | None:
        raw = await self.redis.get(self._key(user_id))
        return UserRead.model_validate_json(raw) if raw else None

    async def delete(self, *, user_id: int) -> None:
        await self.redis.delete(self._key(user_id))
