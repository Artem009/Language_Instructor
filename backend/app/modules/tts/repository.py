from openai import AsyncOpenAI

from app.core.config import settings
from app.core.openai import get_openai_client


class TtsRepository:
    """Єдине місце, яке звертається до OpenAI Text-to-Speech.

    Параметри з .env: TTS_MODEL, TTS_VOICE, TTS_INSTRUCTIONS (тон), TTS_SPEED, TTS_FORMAT.
    Валідацію (ключ, порожній текст) і обробку помилок API (openai.APIError) робить сервіс.
    """

    def __init__(self, client: AsyncOpenAI | None = None) -> None:
        self.client = client or get_openai_client()

    async def synthesize(self, *, text: str) -> bytes:
        """Озвучує текст і повертає аудіо у форматі TTS_FORMAT (за замовчуванням mp3)."""
        params = {}
        if settings.tts_instructions:
            params["instructions"] = settings.tts_instructions

        response = await self.client.audio.speech.create(
            model=settings.tts_model,
            voice=settings.tts_voice,
            input=text,
            response_format=settings.tts_format,
            speed=settings.tts_speed,
            **params,
        )
        return response.content
