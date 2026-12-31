import base64

from google import genai

from app.core.config import settings
from app.core.gemini import get_gemini_client

# TTS_FORMAT -> MIME-тип, який просимо в Gemini. Gemini сам кодує аудіо, ffmpeg не потрібен.
GEMINI_AUDIO_MIME = {
    "mp3": "audio/mp3",
    "opus": "audio/ogg_opus",
    "wav": "audio/wav",
}


class TtsRepository:
    """Єдине місце, яке звертається до Google Gemini TTS (Interactions API).

    Параметри з .env: TTS_MODEL, TTS_FORMAT. Голос і стиль (інтонацію) передає сервіс:
    вони беруться з активного персонажа.
    Валідацію (ключ, порожній текст) і обробку помилок API робить сервіс.
    """

    def __init__(self, client: genai.Client | None = None) -> None:
        self.client = client or get_gemini_client()

    async def synthesize(self, *, text: str, voice: str, style: str | None) -> bytes | None:
        """Озвучує текст і повертає аудіо у форматі TTS_FORMAT; None, якщо Gemini не віддав аудіо."""
        content: dict = {"type": "text", "text": text}
        if style:
            # Стиль (тон, темп, емоція) іде окремо від тексту: text Gemini читає дослівно.
            content["annotations"] = [
                {"type": "speech_metadata", "style": style}
            ]

        interaction = await self.client.aio.interactions.create(
            model=settings.tts_model,
            input=[{"type": "user_input", "content": [content]}],
            response_format={
                "type": "audio",
                "mime_type": GEMINI_AUDIO_MIME[settings.tts_format],
            },
            generation_config={"speech_config": [{"voice": voice}]},
            # Без цього Google зберігає текст і аудіо кожного запиту (платний тариф: 55 днів).
            store=False,
        )

        audio = interaction.output_audio
        if audio is None or not audio.data:
            return None
        data = audio.data
        return base64.b64decode(data) if isinstance(data, str) else data
