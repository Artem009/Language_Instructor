from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.languages.models import Language
from app.modules.languages.repository import LanguageRepository


async def get_public_languages(
    db: AsyncSession, *, include_codes: list[str] | None = None
) -> list[Language]:
    """Мови, які користувач може обрати хоча б в одній ролі,
    плюс include_codes (поточні мови користувача, навіть приховані: щоб показати їх вибраними)."""
    return await LanguageRepository(db).get_public(include_codes=include_codes)


async def get_language(db: AsyncSession, *, code: str) -> Language | None:
    return await LanguageRepository(db).get_by_code(code=code)
