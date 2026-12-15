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


async def transcribe_audio(
    *,
    audio: bytes,
    mime: str,
    prompt: str | None = None,
    duration_seconds: float | None = None,
) -> str:
    """Перевіряє аудіо й повертає розпізнаний текст (може бути порожнім, якщо мовлення не було).

    prompt: підказка для STT за парою мов користувача (таблиця stt_prompts); None = не надсилати.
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

    # ===================== SEND TO OPENAI STT =====================
    try:
        return await SttRepository().transcribe(audio=audio, mime=mime, prompt=prompt)
    except APIError as exc:
        raise SttRequestFailed(str(exc)) from exc
