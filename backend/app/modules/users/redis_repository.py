from datetime import datetime, timezone

from pydantic import ValidationError
from redis.asyncio import Redis

from app.core.redis import KEY_PREFIX
from app.modules.users.schemas import UserRead


class UserRedisRepository:
    """Кеш користувачів у Redis: li:user:{user_id} -> UserRead (без пароля).
    TTL = до expires_at останньої сесії: кожен новий логін перезаписує ключ
    і подовжує TTL, а коли всі сесії згорять, Redis сам прибере ключ."""

    def __init__(self, redis: Redis) -> None:
        self.redis = redis

    @staticmethod
    def _key(user_id: int) -> str:
        return f"{KEY_PREFIX}:user:{user_id}"

    async def set(self, *, user: UserRead, expires_at: datetime) -> None:
        # ========================== SET USER ==========================

        # ===================== CALCULATE TTL UNTIL EXPIRATION =====================
        ttl = int((expires_at - datetime.now(timezone.utc)).total_seconds())
        if ttl <= 0:
            return

        # ===================== SAVE WITH TTL =====================
        await self.redis.set(self._key(user.id), user.model_dump_json(), ex=ttl)

    async def get(self, *, user_id: int) -> UserRead | None:
        raw = await self.redis.get(self._key(user_id))
        if not raw:
            return None
        try:
            return UserRead.model_validate_json(raw)
        except ValidationError:
            # Запис старого формату (до зміни UserRead): вважаємо промахом,
            # виклик перечитає користувача з Postgres і перезапише ключ.
            return None

    async def delete(self, *, user_id: int) -> None:
        await self.redis.delete(self._key(user_id))
