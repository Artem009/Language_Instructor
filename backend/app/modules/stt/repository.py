from openai import AsyncOpenAI

from app.core.config import settings

# Один клієнт на весь застосунок. Створюється при першому запиті,
# щоб застосунок стартував і без OPENAI_API_KEY.
_client: AsyncOpenAI | None = None

# MIME-тип -> розширення файлу: OpenAI визначає формат аудіо за іменем файлу.
_EXTENSIONS = {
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


def _get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=settings.openai_api_key)
    return _client


class SttRepository:
    """Єдине місце, яке звертається до OpenAI Speech-to-Text (модель STT_MODEL, мова STT_LANGUAGE).

    Валідацію (ключ, розмір, формат) і обробку помилок API (openai.APIError) робить сервіс.
    """

    def __init__(self, client: AsyncOpenAI | None = None) -> None:
        self.client = client or _get_client()

    async def transcribe(self, *, audio: bytes, mime: str) -> str:
        """Розпізнає мовлення з аудіо й повертає текст (без пробілів по краях)."""
        # "audio/webm;codecs=opus" -> "audio/webm"
        base_mime = mime.split(";", 1)[0].strip().lower()
        filename = f"audio.{_EXTENSIONS.get(base_mime, 'webm')}"

        params = {}
        if settings.stt_language:
            params["language"] = settings.stt_language

        text = await self.client.audio.transcriptions.create(
            model=settings.stt_model,
            file=(filename, audio, base_mime),
            response_format="text",
            **params,
        )
        return text.strip()
