from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.rooms.models import Room
from app.modules.rooms.repository import RoomRepository
from app.modules.rooms.schemas import RoomCreate, RoomRead


async def create_room(db: AsyncSession, *, data: RoomCreate) -> RoomRead:
    # ========================== CREATE ROOM ==========================

    # ===================== SAVE ROOM =====================
    room = await RoomRepository(db).add(room=Room(title=data.title))

    # ===================== COMMIT AND RETURN ROOM =====================
    await db.commit()
    return RoomRead.model_validate(room)


async def get_room(db: AsyncSession, *, room_id: int) -> RoomRead | None:
    room = await RoomRepository(db).get_by_id(room_id=room_id)
    return RoomRead.model_validate(room) if room else None
