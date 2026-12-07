from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.messages import service
from app.modules.messages.schemas import (
    MessageCreate,
    MessageRead,
    MessageUpdate,
    SortOrder,
)
from app.modules.messages.service import MESSAGES_LIMIT_DEFAULT, MESSAGES_LIMIT_MAX
from app.modules.sessions.dependencies import get_current_user
from app.modules.users.schemas import UserRead

# Повідомлення завжди в межах кімнати: room_id обов'язковий у шляху.
router = APIRouter(prefix="/rooms/{room_id}/messages", tags=["messages"])


def _room_not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "Room not found")


def _message_not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "Message not found")


@router.post("", response_model=MessageRead, status_code=status.HTTP_201_CREATED)
async def create_message(
    room_id: int,
    data: MessageCreate,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Повідомлення поточного користувача (role = user)."""
    try:
        return await service.create_message(
            db, room_id=room_id, user_id=user.id, data=data
        )
    except service.NotRoomMember:
        raise _room_not_found()


@router.get("", response_model=list[MessageRead])
async def list_messages(
    room_id: int,
    limit: int = Query(MESSAGES_LIMIT_DEFAULT, ge=1, le=MESSAGES_LIMIT_MAX),
    offset: int = Query(0, ge=0),
    order: SortOrder = Query(SortOrder.DESC),
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Повідомлення кімнати за датою: `desc` (найновіші першими) або `asc`."""
    try:
        return await service.list_room_messages(
            db, room_id=room_id, user_id=user.id, limit=limit, offset=offset, order=order
        )
    except service.NotRoomMember:
        raise _room_not_found()


@router.get("/{message_id}", response_model=MessageRead)
async def get_message(
    room_id: int,
    message_id: int,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await service.get_message(
            db, room_id=room_id, message_id=message_id, user_id=user.id
        )
    except service.NotRoomMember:
        raise _room_not_found()
    except service.MessageNotFound:
        raise _message_not_found()


@router.patch("/{message_id}", response_model=MessageRead)
async def update_message(
    room_id: int,
    message_id: int,
    data: MessageUpdate,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Змінити текст може лише автор."""
    try:
        return await service.update_message(
            db, room_id=room_id, message_id=message_id, user_id=user.id, data=data
        )
    except service.NotRoomMember:
        raise _room_not_found()
    except service.MessageNotFound:
        raise _message_not_found()


@router.delete("/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_message(
    room_id: int,
    message_id: int,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Видалити може лише автор."""
    try:
        await service.delete_message(
            db, room_id=room_id, message_id=message_id, user_id=user.id
        )
    except service.NotRoomMember:
        raise _room_not_found()
    except service.MessageNotFound:
        raise _message_not_found()
