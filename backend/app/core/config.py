from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# .env лежить у корені репозиторію (поруч з docker-compose.yml)
ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_ENV, extra="ignore")

    database_url: str = "postgresql://app:app@localhost:5432/language_instructor"
    sql_echo: bool = False
    session_ttl_days: int = 30
    redis_url: str = "redis://localhost:6379/0"
    # Ключ Anthropic: порожній дозволено, застосунок стартує; AI-запит без ключа дасть помилку.
    anthropic_api_key: str = ""
    ai_model: str = "claude-haiku-5-5"
    ai_max_tokens: int = 4096
    # Звідки фронтенд може звертатися до API (CORS). У .env: CORS_ORIGINS=["http://localhost:5173"]
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # ===================== VOICE (OpenAI STT / TTS) =====================
    # Ключ OpenAI: порожній дозволено, застосунок стартує; голосовий запит без ключа дасть помилку.
    openai_api_key: str = ""
    # Розпізнавання мовлення (speech-to-text)
    stt_model: str = "gpt-4o-transcribe"
    stt_language: str = "en"  # ISO-639-1, підказка моделі; порожній рядок = автовизначення
    # Синтез мовлення (text-to-speech)
    tts_model: str = "gpt-4o-mini-tts-2025-12-15"
    tts_voice: str = "marin"
    tts_instructions: str = ""  # тон / манера голосу, порожньо = за замовчуванням моделі
    tts_speed: float = Field(default=1.0, ge=0.25, le=4.0)
    tts_format: Literal["mp3", "opus", "aac", "flac", "wav", "pcm"] = "mp3"
    # Ліміти вхідного аудіо (OpenAI приймає файли до 25 МБ)
    voice_max_audio_mb: float = Field(default=10, gt=0, le=25)
    voice_max_duration_seconds: int = Field(default=120, gt=0)

    # ===================== HANDS-FREE (VAD у браузері) =====================
    # Скільки мс тиші завершує репліку. Більше = можна думати довше, не боячись, що обріже.
    voice_silence_ms: int = Field(default=1500, ge=200, le=10000)
    # Звуки, коротші за це (мс), вважаються шумом і не надсилаються.
    voice_min_speech_ms: int = Field(default=400, ge=0, le=5000)
    # Поріг ймовірності мовлення 0-1: вище = менш чутливо (менше реагує на шум).
    voice_vad_threshold: float = Field(default=0.5, gt=0, lt=1)
    # Обов'язковий: без JWT_SECRET у .env застосунок не запуститься.
    jwt_secret: str

    @property
    def async_database_url(self) -> str:
        """Той самий URL, але з async-драйвером asyncpg для SQLAlchemy."""
        url = self.database_url
        for prefix in ("postgresql://", "postgres://"):
            if url.startswith(prefix):
                return "postgresql+asyncpg://" + url[len(prefix):]
        return url


settings = Settings()
