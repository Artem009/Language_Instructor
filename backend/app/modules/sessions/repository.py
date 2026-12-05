import uuid

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.sessions.models import Session


class SessionRepository:
    """Доступ до таблиці sessions. Транзакціями (commit/rollback) керує сервіс."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get(self, *, session_id: uuid.UUID) -> Session | None:
        return await self.db.get(Session, session_id)

    async def add(self, *, session: Session) -> Session:
        """Додає сесію і робить flush, щоб отримати id (без commit)."""
        self.db.add(session)
        await self.db.flush()
        return session

    async def delete(self, *, session_id: uuid.UUID) -> bool:
        """Видаляє сесію. Повертає True, якщо вона існувала (без commit)."""
        result = await self.db.execute(delete(Session).where(Session.id == session_id))
        return result.rowcount > 0
