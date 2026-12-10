from openai import AsyncOpenAI

from app.core.config import settings

# Один клієнт OpenAI на весь застосунок (зараз лише для STT; TTS працює через Gemini, app/core/gemini.py).
# Створюється при першому запиті, щоб застосунок стартував і без OPENAI_API_KEY.
# Без ключа AsyncOpenAI кидає OpenAIError, тому сервіс перевіряє ключ до створення репозиторію.
_client: AsyncOpenAI | None = None


def get_openai_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=settings.openai_api_key)
    return _client
