from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.hands_free.repository import HandsFreeSessionRepository
from app.modules.hands_free.schemas import HandsFreeStarted, HandsFreeUsage
from app.modules.plans import service as plans_service
from app.modules.plans.limits import LimitCode, PlanLimitReached, today_utc
from app.modules.room_members import service as room_members_service


class HandsFreeRoomNotFound(Exception):
    """Кімнати немає або користувач не її учасник."""


class HandsFreeSessionNotFound(Exception):
    """Сесії немає або вона чужа."""


class HandsFreeSessionNotActive(Exception):
    """Сесії немає, вона чужа, з іншої кімнати або вже закрита."""


class HandsFreeLimitReached(PlanLimitReached):
    """Денний ліміт хвилин режиму розмови вичерпано (limit / used у секундах)."""

    code = LimitCode.DAILY_HANDS_FREE


async def get_usage(db: AsyncSession, *, user_id: int) -> HandsFreeUsage:
    """Секунди в режимі розмови за сьогодні (UTC) і денний ліміт плану в секундах."""
    usage, _ = await _get_usage_and_plan(db, user_id=user_id)
    return usage


async def _check_limit(db: AsyncSession, *, user_id: int) -> HandsFreeUsage:
    """Використання за сьогодні; ліміт вичерпано -> HandsFreeLimitReached."""
    usage, plan_code = await _get_usage_and_plan(db, user_id=user_id)
    if usage.limit_seconds is not None and usage.used_seconds_today >= usage.limit_seconds:
        raise HandsFreeLimitReached(
            limit=usage.limit_seconds, used=usage.used_seconds_today, plan=plan_code
        )
    return usage


async def _get_usage_and_plan(
    db: AsyncSession, *, user_id: int
) -> tuple[HandsFreeUsage, str]:
    """Використання за сьогодні й код плану користувача."""
    # ========================== HANDS-FREE USAGE ==========================

    # ===================== SUM TODAY'S SESSIONS =====================
    day_start = datetime.combine(today_utc(), time.min, tzinfo=UTC)
    used = await HandsFreeSessionRepository(db).get_used_seconds(
        user_id=user_id, day_start=day_start, day_end=day_start + timedelta(days=1)
    )

    # ===================== READ PLAN LIMIT =====================
    plan = await plans_service.get_user_plan(db, user_id=user_id)
    minutes = plan.daily_voice_minutes_limit

    # ===================== RETURN USAGE AND PLAN CODE =====================
    usage = HandsFreeUsage(
        used_seconds_today=used,
        limit_seconds=None if minutes is None else minutes * 60,
    )
    return usage, plan.code


async def start_session(db: AsyncSession, *, user_id: int, room_id: int) -> HandsFreeStarted:
    """Починає сесію режиму розмови в кімнаті. Незакриті попередні сесії
    закриваються на їхній останній активності. Денний ліміт уже вичерпано ->
    HandsFreeLimitReached (сесія не створюється)."""
    # ========================== START HANDS-FREE ==========================

    # ===================== CHECK ROOM MEMBERSHIP =====================
    if not await room_members_service.is_member(db, room_id=room_id, user_id=user_id):
        raise HandsFreeRoomNotFound

    # ===================== CLOSE ABANDONED SESSIONS =====================
    repository = HandsFreeSessionRepository(db)
    await repository.close_open(user_id=user_id)
    await db.commit()

    # ===================== CHECK DAILY LIMIT =====================
    await _check_limit(db, user_id=user_id)

    # ===================== OPEN NEW SESSION =====================
    session = await repository.add(user_id=user_id, room_id=room_id)
    await db.commit()

    # ===================== RETURN SESSION AND TODAY'S USAGE =====================
    usage = await get_usage(db, user_id=user_id)
    return HandsFreeStarted(session_id=session.id, **usage.model_dump())


async def stop_session(db: AsyncSession, *, user_id: int, session_id: int) -> HandsFreeUsage:
    """Закриває сесію (ended_at = зараз; уже закрита лишається як є)."""
    # ========================== STOP HANDS-FREE ==========================

    # ===================== CLOSE SESSION =====================
    if not await HandsFreeSessionRepository(db).end(session_id=session_id, user_id=user_id):
        raise HandsFreeSessionNotFound
    await db.commit()

    # ===================== RETURN TODAY'S USAGE =====================
    return await get_usage(db, user_id=user_id)


async def register_activity(
    db: AsyncSession, *, user_id: int, room_id: int, session_id: int
) -> None:
    """Репліка в режимі розмови (до платних кроків STT/AI): last_activity_at = зараз
    і перевірка денного ліміту з урахуванням поточної сесії до цієї миті.
    Сесія не відкрита / чужа / з іншої кімнати -> HandsFreeSessionNotActive.
    Ліміт вичерпано -> сесія закривається (ended_at = зараз), HandsFreeLimitReached."""
    # ========================== REGISTER HANDS-FREE ACTIVITY ==========================

    # ===================== MARK ACTIVITY =====================
    repository = HandsFreeSessionRepository(db)
    if not await repository.touch(session_id=session_id, user_id=user_id, room_id=room_id):
        raise HandsFreeSessionNotActive
    await db.commit()

    # ===================== CHECK DAILY LIMIT =====================
    try:
        await _check_limit(db, user_id=user_id)
    except HandsFreeLimitReached:
        # ===================== LIMIT REACHED: CLOSE SESSION =====================
        await repository.end(session_id=session_id, user_id=user_id)
        await db.commit()
        raise


async def touch_session(
    db: AsyncSession, *, user_id: int, room_id: int, session_id: int
) -> bool:
    """Позначає активність у відкритій сесії (голосова репліка в режимі розмови).
    Закрита, чужа чи неіснуюча сесія тихо ігнорується (False): голос від цього не ламається."""
    touched = await HandsFreeSessionRepository(db).touch(
        session_id=session_id, user_id=user_id, room_id=room_id
    )
    await db.commit()
    return touched


async def get_seconds_by_day(
    db: AsyncSession, *, user_id: int, date_from: date, date_to: date, tz: str
) -> dict[date, int]:
    """Секунди режиму розмови по днях у часовому поясі tz (для статистики)."""
    return await HandsFreeSessionRepository(db).get_seconds_by_day(
        user_id=user_id, date_from=date_from, date_to=date_to, tz=tz
    )
