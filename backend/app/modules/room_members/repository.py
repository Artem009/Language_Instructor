from sqlalchemy import delete, exists, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.modules.room_members.models import RoomMember
from app.modules.rooms.models import Room


class RoomMemberRepository:
    """Доступ до таблиці room_members. Транзакціями (commit/rollback) керує сервіс."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def add(self, *, room_id: int, user_id: int) -> bool:
        """Додає користувача в кімнату (без commit).
        Повертає False, якщо він уже там був (повтор не дає помилки)."""
        result = await self.db.execute(
            insert(RoomMember)
            .values(room_id=room_id, user_id=user_id)
            .on_conflict_do_nothing(index_elements=["room_id", "user_id"])
        )
        return result.rowcount > 0

    async def exists(self, *, room_id: int, user_id: int) -> bool:
        return await self.db.scalar(
            select(
                exists().where(
                    RoomMember.room_id == room_id, RoomMember.user_id == user_id
                )
            )
        )

    async def get_rooms_by_user_id(
        self, *, user_id: int, limit: int, offset: int
    ) -> list[Room]:
        """Сторінка кімнат користувача, від найновіших до найстаріших."""
        result = await self.db.scalars(
            select(Room)
            .join(RoomMember, RoomMember.room_id == Room.id)
            .where(RoomMember.user_id == user_id)
            .order_by(Room.created_at.desc(), Room.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result)

    async def get_sole_room_ids(self, *, user_id: int) -> list[int]:
        """Id кімнат, де користувач єдиний учасник."""
        other = aliased(RoomMember)
        result = await self.db.scalars(
            select(RoomMember.room_id).where(
                RoomMember.user_id == user_id,
                ~exists().where(
                    other.room_id == RoomMember.room_id, other.user_id != user_id
                ),
            )
        )
        return list(result)

    async def delete_by_room_id(self, *, room_id: int) -> None:
        """Прибирає всі зв'язки кімнати з користувачами (без commit).
        Самих користувачів не чіпає."""
        await self.db.execute(delete(RoomMember).where(RoomMember.room_id == room_id))
