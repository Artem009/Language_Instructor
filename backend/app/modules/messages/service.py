from datetime import date, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.prompts import build_system_prompt, build_vocab_training_prompt
from app.modules.ai.schemas import AIChatMessage
from app.modules.ai.service import AIKeyNotConfigured, AIRequestFailed, generate_reply
from app.modules.messages.models import Message, MessageRole
from app.modules.messages.repository import MessageRepository
from app.modules.messages.schemas import (
    MessageCreate,
    MessageExchange,
    MessageRead,
    MessageUpdate,
    SortOrder,
)
from app.modules.companions.service import (
    DEFAULT_COMPANION_GENDER,
    DEFAULT_COMPANION_NAME,
    get_active_companion,
)
from app.modules.languages.service import get_language
from app.modules.personalities.service import get_default_personality, get_personality
from app.modules.room_members.service import is_member
from app.modules.rooms.service import get_room
from app.modules.usage import service as usage_service
from app.modules.users.service import get_user
from app.modules.vocabulary.service import get_training_words

HISTORY_LIMIT_DEFAULT = 50
HISTORY_LIMIT_MAX = 200

MESSAGES_LIMIT_DEFAULT = 50
MESSAGES_LIMIT_MAX = 200


class NotRoomMember(Exception):
    """Кімнати немає або користувач не її учасник (назовні це 404)."""


class MessageNotFound(Exception):
    """Повідомлення немає в цій кімнаті або користувач не його автор (назовні це 404)."""


class NothingToReply(Exception):
    """Останнє повідомлення кімнати не від користувача: відповідати AI нема на що (назовні це 409)."""


class UserNotFound(Exception):
    """Користувача, для якого генерується відповідь, немає в базі (не має статися: запит авторизований)."""


class AIReplyFailed(Exception):
    """AI не відповів. Повідомлення користувача (якщо було) вже збережене в базі."""

    def __init__(
        self, *, user_message: MessageRead | None = None, not_configured: bool = False
    ) -> None:
        super().__init__("AI reply failed")
        self.user_message = user_message
        self.not_configured = not_configured


async def _get_own_message(
    db: AsyncSession, *, room_id: int, message_id: int, user_id: int
) -> Message:
    """Власне повідомлення користувача в кімнаті, де він учасник."""
    # ========================== GET OWN MESSAGE ==========================

    # ===================== CHECK USER IS ROOM MEMBER =====================
    if not await is_member(db, room_id=room_id, user_id=user_id):
        raise NotRoomMember

    # ===================== GET MESSAGE FROM ROOM =====================
    message = await MessageRepository(db).get_in_room(
        room_id=room_id, message_id=message_id
    )

    # ===================== CHECK USER IS AUTHOR =====================
    if message is None or message.user_id != user_id:
        raise MessageNotFound
    return message


async def generate_assistant_reply(
    db: AsyncSession, *, room_id: int, user_id: int
) -> MessageRead:
    """Надсилає AI всю історію кімнати, зберігає й комітить його відповідь (role = assistant).

    user_id: з ким AI розмовляє (його ім'я з профілю й дані активного персонажа
    підставляються в промпт).

    Помилки AI (AIKeyNotConfigured, AIRequestFailed) пробрасує далі: вирішує той, хто викликав.
    """
    # ========================== GENERATE ASSISTANT REPLY ==========================
    repo = MessageRepository(db)

    # ===================== LOAD FULL ROOM HISTORY =====================
    history = await repo.get_all_by_room_id(room_id=room_id)

    # ===================== LOAD USER PROFILE =====================
    user = await get_user(db, user_id=user_id)
    if user is None:
        raise UserNotFound

    # ===================== RESOLVE LANGUAGE NAMES =====================
    # У промпт ідуть англійські назви мов з таблиці languages (персона англійською).
    target = await get_language(db, code=user.target_language)
    native = await get_language(db, code=user.native_language)

    # ===================== LOAD ACTIVE COMPANION =====================
    # Персонаж створюється при реєстрації (і міграцією для старих користувачів);
    # якщо його раптом немає, розмовляє Ельза за замовчуванням, а не помилка.
    companion = await get_active_companion(db, user_id=user_id)
    companion_name = companion.name if companion else DEFAULT_COMPANION_NAME
    companion_gender = companion.gender if companion else DEFAULT_COMPANION_GENDER

    # ===================== LOAD COMPANION PERSONALITY =====================
    personality = None
    if companion:
        personality = await get_personality(db, personality_id=companion.personality_id)
    if personality is None:
        personality = await get_default_personality(db)

    # ===================== BUILD SYSTEM PROMPT FOR USER =====================
    user_name = user.name
    system = build_system_prompt(
        companion_name=companion_name,
        companion_gender=companion_gender.value,
        personality=personality.prompt,
        user_name=user_name,
        target_language=target.name_en,
        native_language=native.name_en,
        level=user.level,
    )

    # ===================== ADD WORDS TO PRACTISE (ROOM VOCAB MODE) =====================
    room = await get_room(db, room_id=room_id, user_id=user_id)
    words = await get_training_words(
        db, user_id=user_id, mode=room.vocab_mode, word_lang=user.target_language
    )
    training = build_vocab_training_prompt(
        user_name=user_name, words=[(w.word, w.translation) for w in words]
    )
    if training:
        system = f"{system}\n\n{training}" if system else training

    # ===================== ASK AI =====================
    reply = await generate_reply(
        messages=[AIChatMessage(role=m.role, content=m.content) for m in history],
        system=system,
    )

    # ===================== SAVE ASSISTANT MESSAGE =====================
    message = await repo.add(
        message=Message(
            room_id=room_id,
            user_id=None,
            role=MessageRole.ASSISTANT.value,
            content=reply,
        )
    )

    # ===================== COMMIT AND RETURN MESSAGE =====================
    await db.commit()
    return MessageRead.model_validate(message)


async def save_user_message(
    db: AsyncSession,
    *,
    room_id: int,
    user_id: int,
    data: MessageCreate,
    count_toward_limit: bool = False,
) -> MessageRead:
    """Зберігає й комітить повідомлення користувача (role = user). Членство не перевіряє.

    Комітимо до виклику AI: якщо AI впаде, повідомлення користувача не загубиться.
    count_toward_limit: зарахувати в денний лічильник повідомлень у тій самій транзакції;
    понад ліміт плану нічого не зберігається, летить DailyMessagesLimitReached.
    """
    # ========================== SAVE USER MESSAGE ==========================

    # ===================== COUNT TOWARD DAILY LIMIT =====================
    if count_toward_limit:
        try:
            await usage_service.count_message(db, user_id=user_id)
        except usage_service.DailyMessagesLimitReached:
            await db.rollback()
            raise

    # ===================== ADD MESSAGE =====================
    message = await MessageRepository(db).add(
        message=Message(
            room_id=room_id,
            user_id=user_id,
            role=MessageRole.USER.value,
            content=data.content,
        )
    )

    # ===================== COMMIT AND RETURN MESSAGE =====================
    await db.commit()
    return MessageRead.model_validate(message)


async def create_message(
    db: AsyncSession, *, room_id: int, user_id: int, data: MessageCreate
) -> MessageExchange:
    """Зберігає повідомлення користувача (role = user) і відповідь AI на нього.
    Повідомлення рахується в денний ліміт плану (понад ліміт: DailyMessagesLimitReached)."""
    # ========================== CREATE MESSAGE ==========================

    # ===================== CHECK USER IS ROOM MEMBER =====================
    if not await is_member(db, room_id=room_id, user_id=user_id):
        raise NotRoomMember

    # ===================== SAVE, COUNT AND COMMIT USER MESSAGE =====================
    user_message = await save_user_message(
        db, room_id=room_id, user_id=user_id, data=data, count_toward_limit=True
    )

    # ===================== GET AI REPLY =====================
    try:
        assistant_message = await generate_assistant_reply(db, room_id=room_id, user_id=user_id)
    except AIKeyNotConfigured as exc:
        raise AIReplyFailed(user_message=user_message, not_configured=True) from exc
    except AIRequestFailed as exc:
        raise AIReplyFailed(user_message=user_message) from exc

    # ===================== RETURN BOTH MESSAGES =====================
    return MessageExchange(user_message=user_message, assistant_message=assistant_message)


async def retry_reply(db: AsyncSession, *, room_id: int, user_id: int) -> MessageRead:
    """Повторює відповідь AI, якщо останнє повідомлення кімнати лишилося без неї."""
    # ========================== RETRY REPLY ==========================

    # ===================== CHECK USER IS ROOM MEMBER =====================
    if not await is_member(db, room_id=room_id, user_id=user_id):
        raise NotRoomMember

    # ===================== CHECK LAST MESSAGE WAITS FOR REPLY =====================
    last = await MessageRepository(db).get_last_by_room_id(room_id=room_id, limit=1)
    if not last or last[0].role != MessageRole.USER.value:
        raise NothingToReply

    # ===================== GET AI REPLY =====================
    try:
        return await generate_assistant_reply(db, room_id=room_id, user_id=user_id)
    except AIKeyNotConfigured as exc:
        raise AIReplyFailed(not_configured=True) from exc
    except AIRequestFailed as exc:
        raise AIReplyFailed() from exc


async def list_room_messages(
    db: AsyncSession,
    *,
    room_id: int,
    user_id: int,
    limit: int = MESSAGES_LIMIT_DEFAULT,
    offset: int = 0,
    order: SortOrder = SortOrder.DESC,
) -> list[MessageRead]:
    """Сторінка повідомлень кімнати, відсортована за датою (за замовчуванням найновіші першими)."""
    # ========================== LIST ROOM MESSAGES ==========================

    # ===================== CHECK USER IS ROOM MEMBER =====================
    if not await is_member(db, room_id=room_id, user_id=user_id):
        raise NotRoomMember

    # ===================== NORMALIZE PAGINATION =====================
    limit = max(1, min(limit, MESSAGES_LIMIT_MAX))
    offset = max(0, offset)

    # ===================== GET MESSAGES PAGE =====================
    messages = await MessageRepository(db).get_page_by_room_id(
        room_id=room_id, limit=limit, offset=offset, order=order
    )

    # ===================== RETURN MESSAGES =====================
    return [MessageRead.model_validate(m) for m in messages]


async def get_message(
    db: AsyncSession, *, room_id: int, message_id: int, user_id: int
) -> MessageRead:
    """Будь-яке повідомлення кімнати, якщо користувач її учасник."""
    # ========================== GET MESSAGE ==========================

    # ===================== CHECK USER IS ROOM MEMBER =====================
    if not await is_member(db, room_id=room_id, user_id=user_id):
        raise NotRoomMember

    # ===================== GET MESSAGE FROM ROOM =====================
    message = await MessageRepository(db).get_in_room(
        room_id=room_id, message_id=message_id
    )
    if message is None:
        raise MessageNotFound

    # ===================== RETURN MESSAGE =====================
    return MessageRead.model_validate(message)


async def update_message(
    db: AsyncSession,
    *,
    room_id: int,
    message_id: int,
    user_id: int,
    data: MessageUpdate,
) -> MessageRead:
    """Змінює текст. Лише автор повідомлення."""
    # ========================== UPDATE MESSAGE ==========================

    # ===================== GET OWN MESSAGE =====================
    message = await _get_own_message(
        db, room_id=room_id, message_id=message_id, user_id=user_id
    )

    # ===================== UPDATE CONTENT =====================
    message = await MessageRepository(db).update_content(
        message=message, content=data.content
    )

    # ===================== COMMIT AND RETURN MESSAGE =====================
    await db.commit()
    return MessageRead.model_validate(message)


async def delete_message(
    db: AsyncSession, *, room_id: int, message_id: int, user_id: int
) -> None:
    """Видаляє повідомлення. Лише автор."""
    # ========================== DELETE MESSAGE ==========================

    # ===================== CHECK OWN MESSAGE =====================
    await _get_own_message(db, room_id=room_id, message_id=message_id, user_id=user_id)

    # ===================== DELETE MESSAGE =====================
    await MessageRepository(db).delete(message_id=message_id)

    # ===================== COMMIT =====================
    await db.commit()


async def get_room_messages(
    db: AsyncSession,
    *,
    room_id: int,
    user_id: int,
    limit: int = HISTORY_LIMIT_DEFAULT,
) -> list[MessageRead]:
    """Історія кімнати: останні `limit` повідомлень у хронологічному порядку
    (для контексту AI)."""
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


async def count_messages_by_day(
    db: AsyncSession, *, user_id: int, days: list[tuple[date, datetime, datetime]]
) -> dict[date, tuple[int, int]]:
    """Репліки по днях (межі днів передає викликач): день -> (користувача, Ельзи)."""
    return await MessageRepository(db).count_by_day(user_id=user_id, days=days)
