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
