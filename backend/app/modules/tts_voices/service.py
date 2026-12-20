from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings

from app.modules.companions.models import CompanionGender
from app.modules.tts.service import synthesize_speech
from app.modules.tts_voices.redis_repository import VoicePreviewRedisRepository
from app.modules.tts_voices.repository import TtsVoiceRepository
from app.modules.tts_voices.schemas import TtsVoiceRead


async def get_voice(db: AsyncSession, *, code: str) -> TtsVoiceRead | None:
    """Голос за назвою або None, якщо такого немає в каталозі."""
    return await TtsVoiceRepository(db).get(code=code)


async def get_listed_voices(
    db: AsyncSession, *, gender: CompanionGender | None = None
) -> list[TtsVoiceRead]:
    """Голоси для вибору (приховані не повертаються); можна відфільтрувати за статтю."""
    return await TtsVoiceRepository(db).get_listed(
        gender=gender.value if gender else None
    )


class VoiceNotFound(Exception):
    """Голосу немає в каталозі (назовні 404)."""


# Що каже голос у зразку (англійською, як говорить персонаж)
PREVIEW_TEXT = "Hi! It's so nice to hear from you. How has your day been so far?"


async def preview_voice(
    db: AsyncSession, *, redis: Redis, code: str, intonation: str | None
) -> bytes:
    """Короткий зразок голосу з інтонацією (аудіо у форматі TTS_FORMAT).
    Готові зразки кешуються в Redis, тож повторне прослуховування безкоштовне.
    Помилки TTS (TtsKeyNotConfigured, TtsRequestFailed) пробрасує далі."""
    # ========================== PREVIEW VOICE ==========================

    # ===================== CHECK VOICE EXISTS =====================
    if await TtsVoiceRepository(db).get(code=code) is None:
        raise VoiceNotFound

    # ===================== RESOLVE STYLE =====================
    style = " ".join((intonation or "").split()) or settings.tts_instructions or None

    # ===================== TRY CACHE =====================
    cache = VoicePreviewRedisRepository(redis)
    cached = await cache.get(voice=code, audio_format=settings.tts_format, style=style)
    if cached:
        return cached

    # ===================== SYNTHESIZE SAMPLE =====================
    audio = await synthesize_speech(text=PREVIEW_TEXT, voice=code, style=style)

    # ===================== SAVE TO CACHE AND RETURN =====================
    await cache.set(voice=code, audio_format=settings.tts_format, style=style, audio=audio)
    return audio
