import uuid
from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.sessions.models import Session


class SessionRepository:
    """Доступ до таблиці sessions. Транзакціями (commit/rollback) керує сервіс."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get(self, *, session_id: uuid.UUID) -> Session | None:
        return await self.db.get(Session, session_id)

    async def get_latest_expires_at(self, *, user_id: int) -> datetime | None:
        """Найпізніший expires_at серед сесій користувача (None, якщо сесій немає)."""
        return await self.db.scalar(
            select(func.max(Session.expires_at)).where(Session.user_id == user_id)
        )

    async def get_ids_by_user_id(self, *, user_id: int) -> list[uuid.UUID]:
        """Id усіх сесій користувача (на всіх пристроях)."""
        result = await self.db.scalars(
            select(Session.id).where(Session.user_id == user_id)
        )
        return list(result)

    async def add(self, *, session: Session) -> Session:
        """Додає сесію і робить flush, щоб отримати id (без commit)."""
        self.db.add(session)
        await self.db.flush()
        return session

    async def delete(self, *, session_id: uuid.UUID) -> bool:
        """Видаляє сесію. Повертає True, якщо вона існувала (без commit)."""
        result = await self.db.execute(delete(Session).where(Session.id == session_id))
        return result.rowcount > 0
