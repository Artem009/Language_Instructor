from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.room_members import service as room_members_service
from app.modules.room_members.service import ROOMS_LIMIT_DEFAULT, ROOMS_LIMIT_MAX
from app.modules.rooms import service
from app.modules.rooms.schemas import RoomCreate, RoomRead, RoomUpdate
from app.modules.sessions.dependencies import get_current_user
from app.modules.users.schemas import UserRead

router = APIRouter(prefix="/rooms", tags=["rooms"])


def _not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "Room not found")


@router.post("", response_model=RoomRead, status_code=status.HTTP_201_CREATED)
async def create_room(
    data: RoomCreate,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await service.create_room(db, user_id=user.id, data=data)


@router.get("", response_model=list[RoomRead])
async def list_rooms(
    limit: int = Query(ROOMS_LIMIT_DEFAULT, ge=1, le=ROOMS_LIMIT_MAX),
    offset: int = Query(0, ge=0),
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Кімнати поточного користувача, найновіші першими."""
    return await room_members_service.get_user_rooms(
        db, user_id=user.id, limit=limit, offset=offset
    )


@router.get("/{room_id}", response_model=RoomRead)
async def get_room(
    room_id: int,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await service.get_room(db, room_id=room_id, user_id=user.id)
    except service.RoomNotFound:
        raise _not_found()


@router.patch("/{room_id}", response_model=RoomRead)
async def update_room(
    room_id: int,
    data: RoomUpdate,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await service.update_room(
            db, room_id=room_id, user_id=user.id, data=data
        )
    except service.RoomNotFound:
        raise _not_found()


@router.delete("/{room_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_room(
    room_id: int,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Видаляє кімнату разом з повідомленнями і зв'язками з користувачами."""
    try:
        await service.delete_room(db, room_id=room_id, user_id=user.id)
    except service.RoomNotFound:
        raise _not_found()
