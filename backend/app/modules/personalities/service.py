from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.personalities.repository import PersonalityRepository
from app.modules.personalities.schemas import PersonalityPrompt, PersonalityRead

# Характер нових персонажів, якщо його не вказали (засіюється міграцією)
DEFAULT_PERSONALITY_CODE = "friend"


class DefaultPersonalityNotFound(Exception):
    """Характеру DEFAULT_PERSONALITY_CODE немає в таблиці personalities (помилка БД)."""


async def get_personality(
    db: AsyncSession, *, personality_id: int
) -> PersonalityPrompt | None:
    """Характер з текстом для AI або None, якщо такого немає."""
    return await PersonalityRepository(db).get(personality_id=personality_id)


async def get_default_personality(db: AsyncSession) -> PersonalityPrompt:
    """Характер за замовчуванням (friend); немає -> DefaultPersonalityNotFound."""
    personality = await PersonalityRepository(db).get_by_code(code=DEFAULT_PERSONALITY_CODE)
    if personality is None:
        raise DefaultPersonalityNotFound(DEFAULT_PERSONALITY_CODE)
    return personality


async def get_visible_personalities(
    db: AsyncSession, *, include_ids: list[int]
) -> list[PersonalityRead]:
    """Характери для вибору плюс include_ids (поточні характери персонажів
    користувача, навіть приховані: інтерфейс показує їх як обрані)."""
    return await PersonalityRepository(db).get_visible(include_ids=include_ids)
