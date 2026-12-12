from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.messages.repository import MessageRepository
from app.modules.room_members.repository import RoomMemberRepository
from app.modules.rooms.models import Room
from app.modules.rooms.repository import RoomRepository
from app.modules.rooms.schemas import RoomCreate, RoomRead, RoomUpdate


class RoomNotFound(Exception):
    """Кімнати немає або користувач не її учасник (назовні це 404)."""


async def _get_member_room(db: AsyncSession, *, room_id: int, user_id: int) -> Room:
    """Кімната, якщо користувач її учасник; інакше RoomNotFound."""
    # ========================== GET MEMBER ROOM ==========================

    # ===================== CHECK USER IS ROOM MEMBER =====================
    if not await RoomMemberRepository(db).exists(room_id=room_id, user_id=user_id):
        raise RoomNotFound

    # ===================== GET ROOM =====================
    room = await RoomRepository(db).get_by_id(room_id=room_id)
    if room is None:
        raise RoomNotFound
    return room


async def create_room(db: AsyncSession, *, user_id: int, data: RoomCreate) -> RoomRead:
    """Створює кімнату і додає в неї автора. Одна транзакція: або все, або нічого."""
    # ========================== CREATE ROOM ==========================

    # ===================== SAVE ROOM =====================
    room = await RoomRepository(db).add(room=Room(title=data.title))

    # ===================== ADD CREATOR TO ROOM MEMBERS =====================
    await RoomMemberRepository(db).add(room_id=room.id, user_id=user_id)

    # ===================== COMMIT AND RETURN ROOM =====================
    await db.commit()
    return RoomRead.model_validate(room)


async def get_room(db: AsyncSession, *, room_id: int, user_id: int) -> RoomRead:
    room = await _get_member_room(db, room_id=room_id, user_id=user_id)
    return RoomRead.model_validate(room)


async def update_room(
    db: AsyncSession, *, room_id: int, user_id: int, data: RoomUpdate
) -> RoomRead:
    # ========================== UPDATE ROOM ==========================

    # ===================== GET ROOM (MEMBERS ONLY) =====================
    room = await _get_member_room(db, room_id=room_id, user_id=user_id)

    # ===================== UPDATE FIELDS (TITLE, VOCAB MODE) =====================
    room = await RoomRepository(db).update(room=room, data=data)

    # ===================== COMMIT AND RETURN ROOM =====================
    await db.commit()
    return RoomRead.model_validate(room)


async def delete_room(db: AsyncSession, *, room_id: int, user_id: int) -> None:
    """Видаляє кімнату: повідомлення, зв'язки з користувачами, саму кімнату.
    Користувачів не чіпає. Одна транзакція."""
    # ========================== DELETE ROOM ==========================

    # ===================== CHECK ROOM EXISTS (MEMBERS ONLY) =====================
    await _get_member_room(db, room_id=room_id, user_id=user_id)

    # ===================== DELETE MESSAGES =====================
    await MessageRepository(db).delete_by_room_id(room_id=room_id)

    # ===================== DELETE ROOM MEMBERS =====================
    await RoomMemberRepository(db).delete_by_room_id(room_id=room_id)

    # ===================== DELETE ROOM =====================
    await RoomRepository(db).delete(room_id=room_id)

    # ===================== COMMIT =====================
    await db.commit()
