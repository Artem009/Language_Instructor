from openai import AsyncOpenAI

from app.core.config import settings
from app.core.openai import get_openai_client

# MIME-тип -> розширення файлу: OpenAI визначає формат аудіо за іменем файлу.
AUDIO_EXTENSIONS = {
    "audio/webm": "webm",
    "audio/ogg": "ogg",
    "audio/mpeg": "mp3",
    "audio/mp3": "mp3",
    "audio/mp4": "mp4",
    "audio/m4a": "m4a",
    "audio/x-m4a": "m4a",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/flac": "flac",
}


def normalize_mime(mime: str) -> str:
    """"audio/webm;codecs=opus" -> "audio/webm"."""
    return mime.split(";", 1)[0].strip().lower()


class SttRepository:
    """Єдине місце, яке звертається до OpenAI Speech-to-Text (модель STT_MODEL, мова STT_LANGUAGE).
    Підказку (prompt) передає сервіс: її текст береться з таблиці stt_prompts за парою мов користувача.

    Валідацію (ключ, розмір, формат) і обробку помилок API (openai.APIError) робить сервіс.
    """

    def __init__(self, client: AsyncOpenAI | None = None) -> None:
        self.client = client or get_openai_client()

    async def transcribe(self, *, audio: bytes, mime: str, prompt: str | None) -> str:
        """Розпізнає мовлення з аудіо й повертає текст (без пробілів по краях).
        prompt: підказка моделі (мови, імена); None або порожньо = без підказки."""
        base_mime = normalize_mime(mime)
        filename = f"audio.{AUDIO_EXTENSIONS.get(base_mime, 'webm')}"

        params = {}
        if settings.stt_language:
            params["language"] = settings.stt_language
        if prompt:
            params["prompt"] = prompt

        text = await self.client.audio.transcriptions.create(
            model=settings.stt_model,
            file=(filename, audio, base_mime),
            response_format="text",
            **params,
        )
        return text.strip()
