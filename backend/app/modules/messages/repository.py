from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.messages.models import Message


class MessageRepository:
    """Доступ до таблиці messages. Транзакціями (commit/rollback) керує сервіс."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def add(self, *, message: Message) -> Message:
        """Додає повідомлення і робить flush, щоб отримати id (без commit)."""
        self.db.add(message)
        await self.db.flush()
        await self.db.refresh(message)  # підтягнути created_at, який ставить БД
        return message

    async def get_last_by_room_id(self, *, room_id: int, limit: int) -> list[Message]:
        """Останні `limit` повідомлень кімнати, від старих до нових."""
        result = await self.db.scalars(
            select(Message)
            .where(Message.room_id == room_id)
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(limit)
        )
        return list(reversed(list(result)))

    async def delete_by_room_id(self, *, room_id: int) -> None:
        """Видаляє всі повідомлення кімнати (без commit)."""
        await self.db.execute(delete(Message).where(Message.room_id == room_id))
