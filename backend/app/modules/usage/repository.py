from datetime import date

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.usage.models import DailyUsage


class DailyUsageRepository:
    """Доступ до таблиці daily_usage. Транзакціями (commit/rollback) керує сервіс."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def increment_messages(self, *, user_id: int, day: date) -> int:
        """Атомарно додає 1 до лічильника повідомлень за день (рядка немає -> створює з 1).
        Повертає нове значення. Без commit."""
        stmt = insert(DailyUsage).values(user_id=user_id, date=day, messages_count=1)
        stmt = stmt.on_conflict_do_update(
            index_elements=[DailyUsage.user_id, DailyUsage.date],
            set_={"messages_count": DailyUsage.messages_count + 1},
        ).returning(DailyUsage.messages_count)
        return await self.db.scalar(stmt)

    async def get_messages_count(self, *, user_id: int, day: date) -> int:
        """Скільки повідомлень за день (немає рядка -> 0)."""
        count = await self.db.scalar(
            select(DailyUsage.messages_count).where(
                DailyUsage.user_id == user_id, DailyUsage.date == day
            )
        )
        return count or 0
