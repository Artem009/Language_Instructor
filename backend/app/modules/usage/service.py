from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.hands_free import service as hands_free_service
from app.modules.plans import service as plans_service
from app.modules.plans.limits import LimitCode, PlanLimitReached, next_daily_reset, today_utc
from app.modules.usage.repository import DailyUsageRepository
from app.modules.usage.schemas import (
    DictionaryUsage,
    HandsFreeDailyUsage,
    MessagesUsage,
    UserUsage,
)
from app.modules.vocabulary import service as vocabulary_service


class DailyMessagesLimitReached(PlanLimitReached):
    """Денний ліміт повідомлень плану вичерпано."""

    code = LimitCode.DAILY_MESSAGES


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


async def get_user_usage(db: AsyncSession, *, user_id: int) -> UserUsage:
    """План користувача й використання за сьогодні (UTC) проти його лімітів."""
    # ========================== USER USAGE ==========================

    # ===================== READ PLAN =====================
    plan = await plans_service.get_user_plan(db, user_id=user_id)

    # ===================== COUNT TODAY'S MESSAGES =====================
    messages = await get_today_messages_count(db, user_id=user_id)

    # ===================== SUM TODAY'S HANDS-FREE TIME =====================
    hands_free = await hands_free_service.get_usage(db, user_id=user_id)

    # ===================== COUNT DICTIONARY WORDS =====================
    words = await vocabulary_service.count_words(db, user_id=user_id)

    # ===================== RETURN USAGE =====================
    return UserUsage(
        plan=plan,
        messages=MessagesUsage(used=messages, limit=plan.daily_messages_limit),
        hands_free=HandsFreeDailyUsage(
            used_seconds=hands_free.used_seconds_today,
            limit_seconds=hands_free.limit_seconds,
        ),
        dictionary=DictionaryUsage(used=words, limit=plan.dictionary_words_limit),
        resets_at=next_daily_reset(),
    )
