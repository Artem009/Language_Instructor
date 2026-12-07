from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.room_members.repository import RoomMemberRepository
from app.modules.rooms.schemas import RoomRead


ROOMS_LIMIT_DEFAULT = 20
ROOMS_LIMIT_MAX = 100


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


async def get_user_rooms(
    db: AsyncSession,
    *,
    user_id: int,
    limit: int = ROOMS_LIMIT_DEFAULT,
    offset: int = 0,
) -> list[RoomRead]:
    """Сторінка кімнат користувача, найновіші першими."""
    # ========================== GET USER ROOMS ==========================

    # ===================== NORMALIZE PAGINATION =====================
    limit = max(1, min(limit, ROOMS_LIMIT_MAX))
    offset = max(0, offset)

    # ===================== GET ROOMS PAGE =====================
    rooms = await RoomMemberRepository(db).get_rooms_by_user_id(
        user_id=user_id, limit=limit, offset=offset
    )

    # ===================== RETURN ROOMS =====================
    return [RoomRead.model_validate(room) for room in rooms]
