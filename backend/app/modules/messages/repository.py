from datetime import date

from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.messages.models import Message
from app.modules.messages.schemas import SortOrder


class MessageRepository:
    """Доступ до таблиці messages. Транзакціями (commit/rollback) керує сервіс."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def add(self, *, message: Message) -> Message:
        """Додає повідомлення і робить flush, щоб отримати id (без commit)."""
        self.db.add(message)
        await self.db.flush()
        await self.db.refresh(message)  # підтягнути created_at і role, які ставить БД
        return message

    async def get_in_room(self, *, room_id: int, message_id: int) -> Message | None:
        """Повідомлення з цим id, лише якщо воно з цієї кімнати."""
        return await self.db.scalar(
            select(Message).where(Message.id == message_id, Message.room_id == room_id)
        )

    async def get_page_by_room_id(
        self, *, room_id: int, limit: int, offset: int, order: SortOrder
    ) -> list[Message]:
        """Сторінка повідомлень кімнати, відсортована за датою створення."""
        if order is SortOrder.ASC:
            ordering = (Message.created_at.asc(), Message.id.asc())
        else:
            ordering = (Message.created_at.desc(), Message.id.desc())
        result = await self.db.scalars(
            select(Message)
            .where(Message.room_id == room_id)
            .order_by(*ordering)
            .limit(limit)
            .offset(offset)
        )
        return list(result)

    async def get_last_by_room_id(self, *, room_id: int, limit: int) -> list[Message]:
        """Останні `limit` повідомлень кімнати, від старих до нових."""
        result = await self.db.scalars(
            select(Message)
            .where(Message.room_id == room_id)
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(limit)
        )
        return list(reversed(list(result)))

    async def get_all_by_room_id(self, *, room_id: int) -> list[Message]:
        """Усі повідомлення кімнати, від старих до нових (історія для AI)."""
        result = await self.db.scalars(
            select(Message)
            .where(Message.room_id == room_id)
            .order_by(Message.created_at.asc(), Message.id.asc())
        )
        return list(result)

    async def update_content(self, *, message: Message, content: str) -> Message:
        """Змінює текст повідомлення і робить flush (без commit)."""
        message.content = content
        await self.db.flush()
        return message

    async def delete(self, *, message_id: int) -> None:
        """Видаляє одне повідомлення (без commit)."""
        await self.db.execute(delete(Message).where(Message.id == message_id))

    async def delete_by_room_id(self, *, room_id: int) -> None:
        """Видаляє всі повідомлення кімнати (без commit)."""
        await self.db.execute(delete(Message).where(Message.room_id == room_id))

    async def count_by_day(
        self, *, user_id: int, date_from: date, date_to: date, tz: str
    ) -> dict[date, tuple[int, int]]:
        """Репліки по днях у часовому поясі tz за [date_from, date_to]:
        день -> (повідомлення користувача, відповіді AI в його кімнатах). Дні без реплік відсутні."""
        rows = await self.db.execute(
            text(
                """
                SELECT (m.created_at AT TIME ZONE :tz)::date AS day,
                       count(*) FILTER (WHERE m.role = 'user') AS user_count,
                       count(*) FILTER (WHERE m.role = 'assistant') AS assistant_count
                FROM messages m
                JOIN room_members rm ON rm.room_id = m.room_id AND rm.user_id = :user_id
                WHERE ((m.role = 'user' AND m.user_id = :user_id) OR m.role = 'assistant')
                  AND m.created_at >= (CAST(:date_from AS date)::timestamp AT TIME ZONE :tz)
                  AND m.created_at < ((CAST(:date_to AS date) + 1)::timestamp AT TIME ZONE :tz)
                GROUP BY day
                """
            ),
            {"user_id": user_id, "date_from": date_from, "date_to": date_to, "tz": tz},
        )
        return {row.day: (row.user_count, row.assistant_count) for row in rows}
