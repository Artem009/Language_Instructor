from openai import APIError

from app.core.config import settings
from app.modules.tts.repository import TtsRepository

# Ліміт OpenAI TTS на довжину вхідного тексту (символів).
TTS_MAX_INPUT_CHARS = 4096


class TtsKeyNotConfigured(Exception):
    """У .env немає OPENAI_API_KEY."""


class TtsTextEmpty(Exception):
    """Текст для озвучення порожній."""


class TtsTextTooLong(Exception):
    """Текст довший за TTS_MAX_INPUT_CHARS."""


class TtsRequestFailed(Exception):
    """Запит до OpenAI TTS не вдався (мережа, ліміти, невалідний ключ тощо)."""


async def synthesize_speech(*, text: str) -> bytes:
    """Перевіряє текст і повертає озвучене аудіо у форматі TTS_FORMAT."""
    # ========================== SYNTHESIZE SPEECH ==========================

    # ===================== CHECK API KEY =====================
    if not settings.openai_api_key:
        raise TtsKeyNotConfigured

    # ===================== VALIDATE TEXT =====================
    text = text.strip()
    if not text:
        raise TtsTextEmpty
    if len(text) > TTS_MAX_INPUT_CHARS:
        raise TtsTextTooLong

    # ===================== SEND TO OPENAI TTS =====================
    try:
        return await TtsRepository().synthesize(text=text)
    except APIError as exc:
        raise TtsRequestFailed(str(exc)) from exc
