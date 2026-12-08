from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.rooms.models import Room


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
        await self.db.refresh(room)  # підтягнути created_at, який ставить БД
        return room

    async def update_title(self, *, room: Room, title: str) -> Room:
        """Змінює назву кімнати і робить flush (без commit)."""
        room.title = title
        await self.db.flush()
        return room

    async def delete(self, *, room_id: int) -> None:
        """Видаляє саму кімнату (без commit)."""
        await self.db.execute(delete(Room).where(Room.id == room_id))
