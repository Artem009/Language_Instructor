from datetime import date, datetime

from sqlalchemy import extract, func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.hands_free.models import HandsFreeSession


class HandsFreeSessionRepository:
    """Доступ до таблиці hands_free_sessions. Транзакціями (commit/rollback) керує сервіс."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def close_open(self, *, user_id: int) -> None:
        """Закриває незакриті сесії користувача (вкладку закрили без «Стоп»):
        кінець = остання активність. Без commit."""
        await self.db.execute(
            update(HandsFreeSession)
            .where(HandsFreeSession.user_id == user_id, HandsFreeSession.ended_at.is_(None))
            .values(ended_at=HandsFreeSession.last_activity_at)
        )

    async def add(self, *, user_id: int, room_id: int) -> HandsFreeSession:
        """Нова сесія (started_at = last_activity_at = now() з БД). Flush, без commit."""
        session = HandsFreeSession(user_id=user_id, room_id=room_id)
        self.db.add(session)
        await self.db.flush()
        await self.db.refresh(session)
        return session

    async def end(self, *, session_id: int, user_id: int) -> bool:
        """Закриває відкриту сесію користувача (ended_at = now()).
        False, якщо такої немає або вона чужа. Уже закрита -> True, без змін. Без commit."""
        owner = await self.db.scalar(
            select(HandsFreeSession.user_id).where(HandsFreeSession.id == session_id)
        )
        if owner != user_id:
            return False
        await self.db.execute(
            update(HandsFreeSession)
            .where(HandsFreeSession.id == session_id, HandsFreeSession.ended_at.is_(None))
            .values(ended_at=func.now())
        )
        return True

    async def touch(self, *, session_id: int, user_id: int, room_id: int) -> bool:
        """last_activity_at = now() для відкритої сесії цього користувача в цій кімнаті.
        False, якщо такої відкритої сесії немає. Без commit."""
        result = await self.db.execute(
            update(HandsFreeSession)
            .where(
                HandsFreeSession.id == session_id,
                HandsFreeSession.user_id == user_id,
                HandsFreeSession.room_id == room_id,
                HandsFreeSession.ended_at.is_(None),
            )
            .values(last_activity_at=func.now())
        )
        return result.rowcount > 0

    async def get_used_seconds(
        self, *, user_id: int, day_start: datetime, day_end: datetime
    ) -> int:
        """Сума тривалостей сесій у межах [day_start, day_end), у секундах.
        Сесія через північ рахується лише своєю частиною в цьому дні;
        у незакритої кінець = last_activity_at."""
        end = func.coalesce(HandsFreeSession.ended_at, HandsFreeSession.last_activity_at)
        clipped = func.least(end, day_end) - func.greatest(HandsFreeSession.started_at, day_start)
        total = await self.db.scalar(
            select(func.coalesce(func.sum(extract("epoch", clipped)), 0)).where(
                HandsFreeSession.user_id == user_id,
                HandsFreeSession.started_at < day_end,
                end > day_start,
            )
        )
        return int(total)


    async def get_seconds_by_day(
        self, *, user_id: int, days: list[tuple[date, datetime, datetime]]
    ) -> dict[date, int]:
        """Секунди режиму розмови по днях: days = (день, початок, кінець) з межами дня
        в часовому поясі користувача. Сесія через північ ділиться між днями; у незакритої
        кінець = last_activity_at. Дні без сесій відсутні."""
        rows = await self.db.execute(
            text(
                """
                WITH days AS (
                    SELECT * FROM unnest(
                        CAST(:days AS date[]), CAST(:starts AS timestamptz[]), CAST(:ends AS timestamptz[])
                    ) AS t(day, day_start, day_end)
                )
                SELECT days.day,
                       sum(extract(epoch FROM
                           least(coalesce(s.ended_at, s.last_activity_at), days.day_end)
                           - greatest(s.started_at, days.day_start))) AS seconds
                FROM days
                JOIN hands_free_sessions s
                  ON s.user_id = :user_id
                 AND s.started_at < days.day_end
                 AND coalesce(s.ended_at, s.last_activity_at) > days.day_start
                GROUP BY days.day
                """
            ),
            {
                "user_id": user_id,
                "days": [d for d, _, _ in days],
                "starts": [start for _, start, _ in days],
                "ends": [end for _, _, end in days],
            },
        )
        return {row.day: int(row.seconds) for row in rows}
