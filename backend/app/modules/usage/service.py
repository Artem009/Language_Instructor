from datetime import UTC, date, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.plans import service as plans_service
from app.modules.plans.limits import LimitCode, PlanLimitReached
from app.modules.usage.repository import DailyUsageRepository


class DailyMessagesLimitReached(PlanLimitReached):
    """Денний ліміт повідомлень плану вичерпано."""

    code = LimitCode.DAILY_MESSAGES


def today_utc() -> date:
    """Поточний день за UTC: межа денних лімітів (00:00 UTC)."""
    return datetime.now(UTC).date()


async def check_messages_limit(db: AsyncSession, *, user_id: int) -> None:
    """Попередня перевірка до платних кроків (STT, AI): ліміт уже вичерпано ->
    DailyMessagesLimitReached. Нічого не змінює."""
    # ========================== CHECK MESSAGES LIMIT ==========================

    # ===================== READ PLAN LIMIT =====================
    plan = await plans_service.get_user_plan(db, user_id=user_id)
    limit = plan.daily_messages_limit
    if limit is None:
        return

    # ===================== COMPARE WITH TODAY'S COUNT =====================
    count = await get_today_messages_count(db, user_id=user_id)
    if count >= limit:
        raise DailyMessagesLimitReached(limit=limit, used=count, plan=plan.code)


async def count_message(db: AsyncSession, *, user_id: int) -> int:
    """Зараховує одне повідомлення в сьогоднішній лічильник, повертає нове значення.
    Якщо воно перевищує ліміт плану: DailyMessagesLimitReached (викликач робить rollback).
    Без commit: викликається в транзакції збереження повідомлення, тож одночасні
    запити не проскочать ліміт (лічильник збільшується атомарно)."""
    # ========================== COUNT MESSAGE ==========================

    # ===================== READ PLAN LIMIT =====================
    plan = await plans_service.get_user_plan(db, user_id=user_id)

    # ===================== INCREMENT TODAY'S COUNTER =====================
    count = await DailyUsageRepository(db).increment_messages(
        user_id=user_id, day=today_utc()
    )

    # ===================== CHECK LIMIT =====================
    limit = plan.daily_messages_limit
    if limit is not None and count > limit:
        # Це повідомлення не збережеться (rollback), тож використано рівно ліміт.
        raise DailyMessagesLimitReached(limit=limit, used=limit, plan=plan.code)
    return count


async def get_today_messages_count(db: AsyncSession, *, user_id: int) -> int:
    """Скільки повідомлень користувач надіслав сьогодні (UTC)."""
    return await DailyUsageRepository(db).get_messages_count(
        user_id=user_id, day=today_utc()
    )
