from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.modules.users.enums import CefrLevel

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
    # Персона співрозмовника: назва файлу з app/modules/ai/personas/ без .md. Порожньо = без системного промпту.
    ai_persona: str = "friend"
    # Модель для перекладу слів у словник (коротка структурована відповідь).
    translation_model: str = "claude-haiku-5-5"

    # ===================== МОВИ НОВОГО КОРИСТУВАЧА =====================
    # Що отримує користувач при реєстрації (далі змінює в профілі).
    # Коди мають бути в таблиці languages, інакше реєстрація впаде.
    default_target_language: str = "en"
    default_native_language: str = "uk"
    default_level: CefrLevel = CefrLevel.B1

    # ===================== FSRS: повторення слів у картках =====================
    # Бажана ймовірність згадати слово в день повторення (0.9 = 90%). Вище = частіші повторення.
    fsrs_desired_retention: float = Field(default=0.9, gt=0, lt=1)
    # Короткі кроки для нового слова, у хвилинах (дефолт fsrs: 1 хв, потім 10 хв).
    # Порожній список = одразу в Review. У .env: FSRS_LEARNING_STEPS=[1,10]
    fsrs_learning_steps: list[float] = Field(default=[1, 10])
    # Кроки для забутого слова, у хвилинах (дефолт fsrs: 10 хв). У .env: FSRS_RELEARNING_STEPS=[10]
    fsrs_relearning_steps: list[float] = Field(default=[10])
    # Найбільший інтервал між повтореннями, у днях (дефолт fsrs: 36500 = 100 років).
    fsrs_maximum_interval: int = Field(default=36500, ge=1)

    # ===================== ЕЛЬЗА ТРЕНУЄ СЛОВА =====================
    # Скільки слів зі словника Ельза отримує в промпт одночасно
    # (auto: найслабші; manual: з галочкою, якщо їх більше, беруться перші).
    vocab_training_words: int = Field(default=10, ge=1, le=50)

    @field_validator("fsrs_learning_steps", "fsrs_relearning_steps")
    @classmethod
    def check_fsrs_steps(cls, v: list[float]) -> list[float]:
        if any(step <= 0 for step in v):
            raise ValueError("FSRS steps must be positive minutes")
        return v
    # Звідки фронтенд може звертатися до API (CORS). У .env: CORS_ORIGINS=["http://localhost:5173"]
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # ===================== VOICE: STT (OpenAI) / TTS (Google Gemini) =====================
    # Ключ OpenAI (розпізнавання): порожній дозволено, застосунок стартує; голосовий запит без ключа дасть помилку.
    openai_api_key: str = ""
    # Розпізнавання мовлення (speech-to-text)
    stt_model: str = "gpt-4o-transcribe"
    stt_language: str = ""  # ISO-639-1, підказка моделі; порожній рядок = автовизначення
    # Текстова підказка для розпізнавання (параметр prompt): які мови очікувати, імена тощо.
    # Масиву мов OpenAI не приймає, тож мови користувача називаємо тут. Шаблон: {target_language}
    # і {native_language} замінюються англійськими назвами мов з профілю. Порожньо = без підказки.
    stt_prompt: str = (
        "A casual conversation between a user and their friend Elsa. "
        "The speaker talks in {target_language} or {native_language}."
    )
    # Синтез мовлення (text-to-speech) через Google Gemini.
    # Ключ Google AI Studio: порожній дозволено; без нього відповідь прийде лише текстом.
    google_api_key: str = ""
    # Версія Gemini API: TTS-моделі зараз доступні лише на v1beta.
    gemini_api_version: str = "v1beta"
    tts_model: str = "gemini-3.8-flash-tts"
    tts_voice: str = "Leda"  # Leda = молодий жіночий голос; список голосів у .env.example
    tts_instructions: str = ""  # стиль голосу (тон, темп, емоція), порожньо = за замовчуванням моделі
    tts_format: Literal["mp3", "opus", "wav"] = "mp3"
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
