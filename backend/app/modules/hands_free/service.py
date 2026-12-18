from datetime import UTC, datetime, time, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.hands_free.repository import HandsFreeSessionRepository
from app.modules.hands_free.schemas import HandsFreeStarted, HandsFreeUsage
from app.modules.plans import service as plans_service
from app.modules.room_members import service as room_members_service
from app.modules.usage.service import today_utc


class HandsFreeRoomNotFound(Exception):
    """Кімнати немає або користувач не її учасник."""


class HandsFreeSessionNotFound(Exception):
    """Сесії немає або вона чужа."""


class HandsFreeSessionNotActive(Exception):
    """Сесії немає, вона чужа, з іншої кімнати або вже закрита."""


class HandsFreeLimitReached(Exception):
    """Денний ліміт хвилин режиму розмови вичерпано."""

    def __init__(self, *, limit_seconds: int, used_seconds_today: int) -> None:
        super().__init__(f"hands-free limit {limit_seconds}s reached")
        self.limit_seconds = limit_seconds
        self.used_seconds_today = used_seconds_today


def _is_exhausted(usage: HandsFreeUsage) -> bool:
    return usage.limit_seconds is not None and usage.used_seconds_today >= usage.limit_seconds


async def get_usage(db: AsyncSession, *, user_id: int) -> HandsFreeUsage:
    """Секунди в режимі розмови за сьогодні (UTC) і денний ліміт плану в секундах."""
    # ========================== HANDS-FREE USAGE ==========================

    # ===================== SUM TODAY'S SESSIONS =====================
    day_start = datetime.combine(today_utc(), time.min, tzinfo=UTC)
    used = await HandsFreeSessionRepository(db).get_used_seconds(
        user_id=user_id, day_start=day_start, day_end=day_start + timedelta(days=1)
    )

    # ===================== READ PLAN LIMIT =====================
    plan = await plans_service.get_user_plan(db, user_id=user_id)
    minutes = plan.daily_voice_minutes_limit

    # ===================== RETURN USAGE =====================
    return HandsFreeUsage(
        used_seconds_today=used,
        limit_seconds=None if minutes is None else minutes * 60,
    )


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
    usage = await get_usage(db, user_id=user_id)
    if _is_exhausted(usage):
        raise HandsFreeLimitReached(**usage.model_dump())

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
    usage = await get_usage(db, user_id=user_id)
    if not _is_exhausted(usage):
        return

    # ===================== LIMIT REACHED: CLOSE SESSION =====================
    await repository.end(session_id=session_id, user_id=user_id)
    await db.commit()
    raise HandsFreeLimitReached(**usage.model_dump())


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
