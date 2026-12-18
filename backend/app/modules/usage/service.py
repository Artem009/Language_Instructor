from datetime import UTC, date, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.usage.repository import DailyUsageRepository


def today_utc() -> date:
    """Поточний день за UTC: межа денних лімітів (00:00 UTC)."""
    return datetime.now(UTC).date()


async def count_message(db: AsyncSession, *, user_id: int) -> int:
    """Зараховує одне повідомлення в сьогоднішній лічильник, повертає нове значення.
    Без commit: викликається в транзакції відправки повідомлення."""
    return await DailyUsageRepository(db).increment_messages(
        user_id=user_id, day=today_utc()
    )


async def get_today_messages_count(db: AsyncSession, *, user_id: int) -> int:
    """Скільки повідомлень користувач надіслав сьогодні (UTC)."""
    return await DailyUsageRepository(db).get_messages_count(
        user_id=user_id, day=today_utc()
    )
