from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.plans.models import Plan
from app.modules.users.models import User


class PlanRepository:
    """Доступ до таблиці plans (лише читання: плани й ліміти змінюються в БД)."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_code(self, *, code: str) -> Plan | None:
        return await self.db.scalar(select(Plan).where(Plan.code == code))

    async def get_all(self) -> list[Plan]:
        """Усі плани, у порядку id (Free, потім Pro)."""
        result = await self.db.scalars(select(Plan).order_by(Plan.id))
        return list(result.all())

    async def get_by_user_id(self, *, user_id: int) -> Plan | None:
        """План користувача або None, якщо користувача немає."""
        return await self.db.scalar(
            select(Plan).join(User, User.plan_id == Plan.id).where(User.id == user_id)
        )
