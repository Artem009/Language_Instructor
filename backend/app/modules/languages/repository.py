from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.languages.models import Language


class LanguageRepository:
    """Доступ до таблиці languages (лише читання: мови додаються міграціями або вручну в БД)."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_code(self, *, code: str) -> Language | None:
        return await self.db.get(Language, code)

    async def get_public(self, *, include_codes: list[str] | None = None) -> list[Language]:
        """Мови, які можна обрати хоча б в одній ролі (цільова або рідна), за кодом.
        include_codes: додати ці мови, навіть якщо вони приховані (поточні мови користувача)."""
        condition = or_(Language.can_target, Language.can_native)
        if include_codes:
            condition = or_(condition, Language.code.in_(include_codes))
        result = await self.db.scalars(
            select(Language).where(condition).order_by(Language.code)
        )
        return list(result.all())
