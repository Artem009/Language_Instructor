from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.room_members.repository import RoomMemberRepository
from app.modules.rooms.schemas import RoomRead


class RoomOrUserNotFound(Exception):
    pass


async def add_member(db: AsyncSession, *, room_id: int, user_id: int) -> bool:
    """Додає користувача в кімнату. True, якщо додали; False, якщо вже був."""
    # ========================== ADD MEMBER ==========================

    # ===================== ADD USER TO ROOM =====================
    try:
        added = await RoomMemberRepository(db).add(room_id=room_id, user_id=user_id)
        await db.commit()
    except IntegrityError as exc:  # немає такої кімнати або користувача
        await db.rollback()
        raise RoomOrUserNotFound from exc

    # ===================== RETURN RESULT =====================
    return added


async def is_member(db: AsyncSession, *, room_id: int, user_id: int) -> bool:
    return await RoomMemberRepository(db).exists(room_id=room_id, user_id=user_id)


async def get_user_rooms(db: AsyncSession, *, user_id: int) -> list[RoomRead]:
    rooms = await RoomMemberRepository(db).get_rooms_by_user_id(user_id=user_id)
    return [RoomRead.model_validate(room) for room in rooms]
