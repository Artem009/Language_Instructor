from google.genai import errors as genai_errors
from google.genai import _interactions_errors as interactions_errors

from app.core.config import settings
from app.modules.tts.repository import TtsRepository

# Обмеження на довжину тексту для озвучення (символів).
# Gemini TTS приймає до 8192 токенів; 8000 символів (~2000 токенів) з великим запасом.
TTS_MAX_INPUT_CHARS = 8000

# Помилки Gemini: Interactions API кидає власні (з приватного модуля SDK), решта SDK — errors.APIError.
GEMINI_ERRORS = (genai_errors.APIError, interactions_errors.APIError)


class TtsKeyNotConfigured(Exception):
    """У .env немає GOOGLE_API_KEY."""


class TtsTextEmpty(Exception):
    """Текст для озвучення порожній."""


class TtsTextTooLong(Exception):
    """Текст довший за TTS_MAX_INPUT_CHARS."""


class TtsRequestFailed(Exception):
    """Запит до Gemini TTS не вдався (мережа, ліміти, невалідний ключ, немає аудіо тощо)."""


async def synthesize_speech(
    *, text: str, voice: str | None = None, style: str | None = None
) -> bytes:
    """Перевіряє текст і повертає озвучене аудіо у форматі TTS_FORMAT.
    voice: голос Gemini (голос персонажа); None = TTS_VOICE з .env.
    style: інтонація (тон, темп, емоція) персонажа; None = TTS_INSTRUCTIONS з .env."""
    # ========================== SYNTHESIZE SPEECH ==========================

    # ===================== CHECK API KEY =====================
    if not settings.google_api_key:
        raise TtsKeyNotConfigured

    # ===================== VALIDATE TEXT =====================
    text = text.strip()
    if not text:
        raise TtsTextEmpty
    if len(text) > TTS_MAX_INPUT_CHARS:
        raise TtsTextTooLong

    # ===================== SEND TO GEMINI TTS =====================
    try:
        audio = await TtsRepository().synthesize(
            text=text,
            voice=voice or settings.tts_voice,
            style=style or settings.tts_instructions or None,
        )
    except GEMINI_ERRORS as exc:
        raise TtsRequestFailed(str(exc)) from exc

    # ===================== CHECK AUDIO RETURNED =====================
    if not audio:
        raise TtsRequestFailed("Gemini returned no audio")
    return audio
