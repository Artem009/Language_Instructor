from pydantic import BaseModel

from app.modules.messages.schemas import MessageRead


class VoiceExchange(BaseModel):
    """Результат голосового повідомлення: обидва повідомлення й озвучена відповідь.

    audio = None, якщо озвучити не вдалося (тоді відповідь лише текстом).
    """

    user_message: MessageRead
    assistant_message: MessageRead
    audio: bytes | None
    audio_format: str


class VoiceExchangeResponse(BaseModel):
    """Відповідь POST /rooms/{room_id}/voice.

    audio_base64 = None, якщо озвучити не вдалося: тоді показуємо відповідь лише текстом.
    """

    user_message: MessageRead
    assistant_message: MessageRead
    audio_base64: str | None
    audio_mime: str | None


class VoiceConfig(BaseModel):
    """Відповідь GET /voice/config: налаштування режиму вільних рук (VAD у браузері) з .env."""

    silence_ms: int  # тиша, що завершує репліку (VOICE_SILENCE_MS)
    min_speech_ms: int  # коротші звуки = шум, не надсилаються (VOICE_MIN_SPEECH_MS)
    vad_threshold: float  # поріг ймовірності мовлення 0-1 (VOICE_VAD_THRESHOLD)
