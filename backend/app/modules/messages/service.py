from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.messages.models import Message
from app.modules.messages.repository import MessageRepository
from app.modules.messages.schemas import MessageCreate, MessageRead
from app.modules.room_members.service import is_member

HISTORY_LIMIT_DEFAULT = 50
HISTORY_LIMIT_MAX = 200


class NotRoomMember(Exception):
    pass


async def create_message(
    db: AsyncSession, *, room_id: int, user_id: int, data: MessageCreate
) -> MessageRead:
    # ========================== CREATE MESSAGE ==========================

    # ===================== CHECK USER IS ROOM MEMBER =====================
    if not await is_member(db, room_id=room_id, user_id=user_id):
        raise NotRoomMember

    # ===================== SAVE MESSAGE =====================
    message = await MessageRepository(db).add(
        message=Message(room_id=room_id, user_id=user_id, content=data.content)
    )

    # ===================== COMMIT AND RETURN MESSAGE =====================
    await db.commit()
    return MessageRead.model_validate(message)


async def get_room_messages(
    db: AsyncSession,
    *,
    room_id: int,
    user_id: int,
    limit: int = HISTORY_LIMIT_DEFAULT,
) -> list[MessageRead]:
    """Історія кімнати: останні `limit` повідомлень у хронологічному порядку."""
    # ========================== GET ROOM MESSAGES ==========================

    # ===================== CHECK USER IS ROOM MEMBER =====================
    if not await is_member(db, room_id=room_id, user_id=user_id):
        raise NotRoomMember

    # ===================== GET LAST MESSAGES =====================
    limit = max(1, min(limit, HISTORY_LIMIT_MAX))
    messages = await MessageRepository(db).get_last_by_room_id(
        room_id=room_id, limit=limit
    )

    # ===================== RETURN MESSAGES =====================
    return [MessageRead.model_validate(m) for m in messages]
