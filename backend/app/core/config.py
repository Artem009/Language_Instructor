from pathlib import Path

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
