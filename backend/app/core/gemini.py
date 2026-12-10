from google import genai

from app.core.config import settings

# Один клієнт Google Gen AI (Gemini) на весь застосунок; зараз ним користується лише TTS.
# Створюється при першому запиті, щоб застосунок стартував і без GOOGLE_API_KEY.
# Ключ перевіряє сервіс до створення репозиторію.
_client: genai.Client | None = None


def get_gemini_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.google_api_key)
    return _client
