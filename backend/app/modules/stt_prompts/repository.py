from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.stt_prompts.models import SttPrompt


class SttPromptRepository:
    """Доступ до таблиці stt_prompts (лише читання: підказки додаються міграціями або вручну в БД)."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get(self, *, target_language: str, native_language: str) -> SttPrompt | None:
        """Підказка для пари мов (мова навчання, рідна) або None, якщо її немає."""
        return await self.db.get(SttPrompt, (target_language, native_language))
