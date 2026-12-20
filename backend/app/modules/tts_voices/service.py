from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.companions.models import CompanionGender
from app.modules.tts_voices.repository import TtsVoiceRepository
from app.modules.tts_voices.schemas import TtsVoiceRead


async def get_voice(db: AsyncSession, *, code: str) -> TtsVoiceRead | None:
    """Голос за назвою або None, якщо такого немає в каталозі."""
    return await TtsVoiceRepository(db).get(code=code)


async def get_listed_voices(
    db: AsyncSession, *, gender: CompanionGender | None = None
) -> list[TtsVoiceRead]:
    """Голоси для вибору (приховані не повертаються); можна відфільтрувати за статтю."""
    return await TtsVoiceRepository(db).get_listed(
        gender=gender.value if gender else None
    )
