from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.rooms.models import Room
from app.modules.rooms.schemas import RoomUpdate


class RoomRepository:
    """Доступ до таблиці rooms. Транзакціями (commit/rollback) керує сервіс."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, *, room_id: int) -> Room | None:
        return await self.db.get(Room, room_id)

    async def add(self, *, room: Room) -> Room:
        """Додає кімнату і робить flush, щоб отримати id (без commit)."""
        self.db.add(room)
        await self.db.flush()
        await self.db.refresh(room)  # підтягнути created_at і vocab_mode, які ставить БД
        return room

    async def update(self, *, room: Room, data: RoomUpdate) -> Room:
        """Змінює лише передані поля (title, vocab_mode) і робить flush (без commit).
        null ігноруємо: обидві колонки NOT NULL."""
        changes = data.model_dump(exclude_unset=True, exclude_none=True)
        for field, value in changes.items():
            setattr(room, field, value)
        await self.db.flush()
        return room

    async def delete(self, *, room_id: int) -> None:
        """Видаляє саму кімнату (без commit)."""
        await self.db.execute(delete(Room).where(Room.id == room_id))

    async def delete_many(self, *, room_ids: list[int]) -> None:
        """Видаляє кілька кімнат (без commit). Їхні повідомлення, зв'язки з користувачами
        й сесії режиму розмови прибирає БД (ON DELETE CASCADE)."""
        if room_ids:
            await self.db.execute(delete(Room).where(Room.id.in_(room_ids)))
