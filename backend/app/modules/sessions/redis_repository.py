import uuid
from datetime import datetime, timezone

from redis.asyncio import Redis

from app.core.redis import KEY_PREFIX
from app.modules.sessions.schemas import SessionCacheData


class SessionRedisRepository:
    """Кеш сесій у Redis: li:session:{session_id} -> {"user_id": ...}."""

    def __init__(self, redis: Redis) -> None:
        self.redis = redis

    @staticmethod
    def _key(session_id: uuid.UUID) -> str:
        return f"{KEY_PREFIX}:session:{session_id}"

    async def set(
        self, *, session_id: uuid.UUID, data: SessionCacheData, expires_at: datetime
    ) -> None:
        # ========================== SET SESSION ==========================

        # ===================== CALCULATE TTL UNTIL EXPIRATION =====================
        ttl = int((expires_at - datetime.now(timezone.utc)).total_seconds())
        if ttl <= 0:
            return  # сесія вже прострочена, кешувати нічого

        # ===================== SAVE WITH TTL =====================
        await self.redis.set(self._key(session_id), data.model_dump_json(), ex=ttl)

    async def get(self, *, session_id: uuid.UUID) -> SessionCacheData | None:
        raw = await self.redis.get(self._key(session_id))
        return SessionCacheData.model_validate_json(raw) if raw else None

    async def delete(self, *, session_id: uuid.UUID) -> None:
        await self.redis.delete(self._key(session_id))

    async def delete_many(self, *, session_ids: list[uuid.UUID]) -> None:
        """Видаляє ключі кількох сесій однією командою (порожній список = нічого)."""
        if session_ids:
            await self.redis.delete(*(self._key(sid) for sid in session_ids))
