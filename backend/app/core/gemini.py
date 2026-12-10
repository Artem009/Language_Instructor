from google import genai

from app.core.config import settings

# Один клієнт Google Gen AI (Gemini) на весь застосунок; зараз ним користується лише TTS.
# Створюється при першому запиті, щоб застосунок стартував і без GOOGLE_API_KEY.
# Ключ перевіряє сервіс до створення репозиторію.
_client: genai.Client | None = None


def get_gemini_client() -> genai.Client:
    global _client
    if _client is None:
        # TTS-моделі Gemini доступні лише на v1beta; SDK 3.x за замовчуванням ходить на v1 (там 404).
        _client = genai.Client(
            api_key=settings.google_api_key,
            http_options={"api_version": settings.gemini_api_version},
        )
    return _client
