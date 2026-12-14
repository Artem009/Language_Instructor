from openai import APIError

from app.core.config import settings
from app.modules.stt.repository import AUDIO_EXTENSIONS, SttRepository, normalize_mime


class SttKeyNotConfigured(Exception):
    """У .env немає OPENAI_API_KEY."""


class AudioEmpty(Exception):
    """Аудіо порожнє (0 байт)."""


class AudioTooLarge(Exception):
    """Аудіо більше за VOICE_MAX_AUDIO_MB."""


class AudioTooLong(Exception):
    """Запис довший за VOICE_MAX_DURATION_SECONDS."""


class UnsupportedAudioFormat(Exception):
    """MIME-тип аудіо не підтримується."""


class SttRequestFailed(Exception):
    """Запит до OpenAI STT не вдався (мережа, ліміти, невалідний ключ тощо)."""


# Плейсхолдери в шаблоні STT_PROMPT (значення = англійські назви мов з профілю)
TARGET_LANGUAGE_PLACEHOLDER = "{target_language}"
NATIVE_LANGUAGE_PLACEHOLDER = "{native_language}"


def build_stt_prompt(*, target_language: str, native_language: str) -> str | None:
    """Підказка для STT із шаблону STT_PROMPT з мовами користувача. Порожній шаблон = None."""
    template = settings.stt_prompt.strip()
    if not template:
        return None
    return template.replace(TARGET_LANGUAGE_PLACEHOLDER, target_language).replace(
        NATIVE_LANGUAGE_PLACEHOLDER, native_language
    )


async def transcribe_audio(
    *,
    audio: bytes,
    mime: str,
    target_language: str,
    native_language: str,
    duration_seconds: float | None = None,
) -> str:
    """Перевіряє аудіо й повертає розпізнаний текст (може бути порожнім, якщо мовлення не було).

    target_language / native_language: англійські назви мов користувача (для підказки STT).
    duration_seconds: тривалість запису за даними клієнта (таймер на фронтенді), якщо відома.
    """
    # ========================== TRANSCRIBE AUDIO ==========================

    # ===================== CHECK API KEY =====================
    if not settings.openai_api_key:
        raise SttKeyNotConfigured

    # ===================== VALIDATE AUDIO =====================
    if not audio:
        raise AudioEmpty
    if len(audio) > settings.voice_max_audio_mb * 1024 * 1024:
        raise AudioTooLarge
    if duration_seconds is not None and duration_seconds > settings.voice_max_duration_seconds:
        raise AudioTooLong
    if normalize_mime(mime) not in AUDIO_EXTENSIONS:
        raise UnsupportedAudioFormat(mime)

    # ===================== BUILD PROMPT WITH USER LANGUAGES =====================
    prompt = build_stt_prompt(
        target_language=target_language, native_language=native_language
    )

    # ===================== SEND TO OPENAI STT =====================
    try:
        return await SttRepository().transcribe(audio=audio, mime=mime, prompt=prompt)
    except APIError as exc:
        raise SttRequestFailed(str(exc)) from exc
