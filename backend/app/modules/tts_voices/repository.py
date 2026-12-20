from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tts_voices.models import TtsVoice
from app.modules.tts_voices.schemas import TtsVoiceRead


class TtsVoiceRepository:
    """Доступ до таблиці tts_voices (лише читання: каталог змінюється в БД)."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get(self, *, code: str) -> TtsVoiceRead | None:
        voice = await self.db.get(TtsVoice, code)
        return TtsVoiceRead.model_validate(voice) if voice else None

    async def get_listed(self, *, gender: str | None) -> list[TtsVoiceRead]:
        """Голоси для вибору (is_listed), за назвою; gender = None означає всі статі."""
        query = select(TtsVoice).where(TtsVoice.is_listed.is_(True))
        if gender is not None:
            query = query.where(TtsVoice.gender == gender)
        result = await self.db.scalars(query.order_by(TtsVoice.code))
        return [TtsVoiceRead.model_validate(v) for v in result.all()]
