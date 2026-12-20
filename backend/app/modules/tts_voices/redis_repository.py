import base64
import hashlib

from redis.asyncio import Redis

from app.core.redis import KEY_PREFIX

# Скільки тримаємо готовий зразок голосу: озвучення платне, а зразок не змінюється.
PREVIEW_TTL_SECONDS = 7 * 24 * 3600


class VoicePreviewRedisRepository:
    """Кеш зразків голосу в Redis: li:tts_preview:{voice}:{format}:{hash стилю} -> аудіо (base64)."""

    def __init__(self, redis: Redis) -> None:
        self.redis = redis

    @staticmethod
    def _key(voice: str, audio_format: str, style: str | None) -> str:
        style_hash = hashlib.sha256((style or "").encode()).hexdigest()[:16]
        return f"{KEY_PREFIX}:tts_preview:{voice}:{audio_format}:{style_hash}"

    async def get(self, *, voice: str, audio_format: str, style: str | None) -> bytes | None:
        raw = await self.redis.get(self._key(voice, audio_format, style))
        return base64.b64decode(raw) if raw else None

    async def set(
        self, *, voice: str, audio_format: str, style: str | None, audio: bytes
    ) -> None:
        await self.redis.set(
            self._key(voice, audio_format, style),
            base64.b64encode(audio).decode(),
            ex=PREVIEW_TTL_SECONDS,
        )
