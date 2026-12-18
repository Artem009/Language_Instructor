from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.hands_free import service as hands_free_service
from app.modules.messages import service as messages_service
from app.modules.plans import service as plans_service
from app.modules.plans.limits import LimitCode, PlanLimitReached, next_daily_reset, today_utc
from app.modules.usage.repository import DailyUsageRepository
from app.modules.usage.schemas import (
    DayStats,
    DictionaryUsage,
    HandsFreeDailyUsage,
    MessagesUsage,
    StatsTotals,
    UserStats,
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


# Найдовший період статистики за один запит, у днях.
STATS_MAX_DAYS = 366


class InvalidStatsRange(Exception):
    """Початок пізніше кінця або період довший за STATS_MAX_DAYS."""


async def get_user_stats(
    db: AsyncSession, *, user_id: int, date_from: date, date_to: date, tz: str
) -> UserStats:
    """Статистика по днях за [date_from, date_to] у часовому поясі tz (дні з нулями теж)."""
    # ========================== USER STATS ==========================

    # ===================== CHECK RANGE =====================
    if date_from > date_to or (date_to - date_from).days + 1 > STATS_MAX_DAYS:
        raise InvalidStatsRange

    # ===================== DAY BOUNDS IN USER'S TIME ZONE =====================
    # Межі рахує Python (zoneinfo + пакет tzdata), а не Postgres: браузери можуть
    # надіслати старі назви поясів (Europe/Kiev), яких у системній базі поясів немає.
    zone = ZoneInfo(tz)
    bounds: list[tuple[date, datetime, datetime]] = []
    day = date_from
    while day <= date_to:
        next_day = day + timedelta(days=1)
        bounds.append(
            (day, datetime.combine(day, time.min, zone), datetime.combine(next_day, time.min, zone))
        )
        day = next_day

    # ===================== COUNT MESSAGES BY DAY =====================
    messages = await messages_service.count_messages_by_day(db, user_id=user_id, days=bounds)

    # ===================== SUM HANDS-FREE TIME BY DAY =====================
    hands_free = await hands_free_service.get_seconds_by_day(db, user_id=user_id, days=bounds)

    # ===================== FILL EVERY DAY AND TOTALS =====================
    days: list[DayStats] = []
    for day, _, _ in bounds:
        user_count, assistant_count = messages.get(day, (0, 0))
        days.append(
            DayStats(
                date=day,
                user_messages=user_count,
                assistant_messages=assistant_count,
                hands_free_seconds=hands_free.get(day, 0),
            )
        )
    totals = StatsTotals(
        user_messages=sum(d.user_messages for d in days),
        assistant_messages=sum(d.assistant_messages for d in days),
        hands_free_seconds=sum(d.hands_free_seconds for d in days),
    )

    # ===================== RETURN STATS =====================
    return UserStats(date_from=date_from, date_to=date_to, tz=tz, days=days, totals=totals)
