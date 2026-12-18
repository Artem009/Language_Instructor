from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.plans.models import Plan


class PlanRepository:
    """Доступ до таблиці plans (лише читання: плани й ліміти змінюються в БД)."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_code(self, *, code: str) -> Plan | None:
        return await self.db.scalar(select(Plan).where(Plan.code == code))
