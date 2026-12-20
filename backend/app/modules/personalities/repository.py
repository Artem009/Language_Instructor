from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.personalities.models import Personality
from app.modules.personalities.schemas import PersonalityPrompt, PersonalityRead


class PersonalityRepository:
    """Доступ до таблиці personalities (лише читання: характери додаються в БД)."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get(self, *, personality_id: int) -> PersonalityPrompt | None:
        personality = await self.db.get(Personality, personality_id)
        return PersonalityPrompt.model_validate(personality) if personality else None

    async def get_by_code(self, *, code: str) -> PersonalityPrompt | None:
        personality = await self.db.scalar(
            select(Personality).where(Personality.code == code)
        )
        return PersonalityPrompt.model_validate(personality) if personality else None

    async def get_visible(self, *, include_ids: list[int]) -> list[PersonalityRead]:
        """Видимі характери (is_listed) плюс характери з include_ids, навіть приховані;
        у порядку id."""
        condition = Personality.is_listed.is_(True)
        if include_ids:
            condition = or_(condition, Personality.id.in_(include_ids))
        result = await self.db.scalars(
            select(Personality).where(condition).order_by(Personality.id)
        )
        return [PersonalityRead.model_validate(p) for p in result.all()]
