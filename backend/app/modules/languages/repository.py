from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.languages.models import Language


class LanguageRepository:
    """Доступ до таблиці languages (лише читання: мови додаються міграціями або вручну в БД)."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_code(self, *, code: str) -> Language | None:
        return await self.db.get(Language, code)

    async def get_public(self) -> list[Language]:
        """Мови, які можна обрати хоча б в одній ролі (цільова або рідна), за кодом."""
        result = await self.db.scalars(
            select(Language)
            .where(or_(Language.can_target, Language.can_native))
            .order_by(Language.code)
        )
        return list(result.all())
