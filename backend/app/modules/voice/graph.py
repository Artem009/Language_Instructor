"""Голосовий конвеєр як граф LangGraph: вузол на кожен крок.

check_member -> transcribe -(порожньо)-> END
                           -(є текст)--> save_user_message -> generate_reply -> synthesize -> END

Сесія БД передається через config["configurable"]["db"], а не через стан:
стан містить лише дані запиту й результати кроків.
"""

import logging
from typing import TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.service import AIKeyNotConfigured, AIRequestFailed
from app.modules.companions.service import get_active_speech
from app.modules.messages.schemas import MessageCreate, MessageRead
from app.modules.messages.service import (
    AIReplyFailed,
    NotRoomMember,
    generate_assistant_reply,
    save_user_message,
)
from app.modules.room_members.service import is_member
from app.modules.stt.service import transcribe_audio
from app.modules.stt_prompts.service import get_stt_prompt
from app.modules.tts.service import (
    TtsKeyNotConfigured,
    TtsRequestFailed,
    TtsTextEmpty,
    TtsTextTooLong,
    synthesize_speech,
)
from app.modules.usage.service import check_messages_limit

logger = logging.getLogger(__name__)


class TranscriptTooLong(Exception):
    """Розпізнаний текст довший, ніж дозволено для повідомлення."""


class VoiceState(TypedDict, total=False):
    # Вхід
    room_id: int
    user_id: int
    # Коди мов користувача (з профілю): для підказки STT
    target_language: str
    native_language: str
    audio: bytes
    mime: str
    duration_seconds: float | None
    # True = кнопка мікрофона (рахується в денний ліміт повідомлень);
    # False = режим розмови (його обмежують хвилини, не повідомлення)
    count_message: bool
    # Результати кроків
    transcript: str
    user_message: MessageRead
    assistant_message: MessageRead
    reply_audio: bytes | None


def _db(config: RunnableConfig) -> AsyncSession:
    return config["configurable"]["db"]


# ===================== NODES =====================


async def check_member(state: VoiceState, config: RunnableConfig) -> VoiceState:
    """Кімната існує й користувач її учасник, інакше NotRoomMember (до платного STT).
    Для кнопки мікрофона ще й денний ліміт повідомлень не вичерпано (DailyMessagesLimitReached)."""
    if not await is_member(_db(config), room_id=state["room_id"], user_id=state["user_id"]):
        raise NotRoomMember
    if state.get("count_message"):
        await check_messages_limit(_db(config), user_id=state["user_id"])
    return {}


async def transcribe(state: VoiceState, config: RunnableConfig) -> VoiceState:
    """Аудіо -> текст через сервіс STT (помилки STT летять далі).
    Підказка STT береться з таблиці stt_prompts за парою мов користувача;
    якщо для пари її немає, підказка не надсилається."""
    prompt = await get_stt_prompt(
        _db(config),
        target_language=state["target_language"],
        native_language=state["native_language"],
    )
    text = await transcribe_audio(
        audio=state["audio"],
        mime=state["mime"],
        prompt=prompt,
        duration_seconds=state.get("duration_seconds"),
    )
    return {"transcript": text.strip()}


def route_after_transcribe(state: VoiceState) -> str:
    """Тиша або нерозбірливо: зупиняємо граф, нічого не зберігаємо."""
    return "save_user_message" if state["transcript"] else END


async def save_user_message_node(state: VoiceState, config: RunnableConfig) -> VoiceState:
    """Зберігає й комітить розпізнаний текст як повідомлення користувача."""
    try:
        data = MessageCreate(content=state["transcript"])
    except ValidationError as exc:
        raise TranscriptTooLong from exc
    message = await save_user_message(
        _db(config),
        room_id=state["room_id"],
        user_id=state["user_id"],
        data=data,
        count_toward_limit=state.get("count_message", False),
    )
    return {"user_message": message}


async def generate_reply_node(state: VoiceState, config: RunnableConfig) -> VoiceState:
    """Відповідь Claude (LangChain) на всю історію кімнати; зберігається в базі."""
    try:
        message = await generate_assistant_reply(
            _db(config), room_id=state["room_id"], user_id=state["user_id"]
        )
    except AIKeyNotConfigured as exc:
        raise AIReplyFailed(user_message=state["user_message"], not_configured=True) from exc
    except AIRequestFailed as exc:
        raise AIReplyFailed(user_message=state["user_message"]) from exc
    return {"assistant_message": message}


async def synthesize(state: VoiceState, config: RunnableConfig) -> VoiceState:
    """Озвучує відповідь голосом та інтонацією активного персонажа (немає персонажа:
    TTS_VOICE / TTS_INSTRUCTIONS). Якщо TTS впав, гілка «лише текст»: reply_audio = None."""
    voice, style = await get_active_speech(_db(config), user_id=state["user_id"])
    try:
        audio = await synthesize_speech(
            text=state["assistant_message"].content, voice=voice, style=style
        )
    except (TtsKeyNotConfigured, TtsTextEmpty, TtsTextTooLong, TtsRequestFailed) as exc:
        logger.warning("TTS failed, replying with text only: %r", exc)
        audio = None
    return {"reply_audio": audio}


# ===================== GRAPH =====================


def build_voice_graph():
    graph = StateGraph(VoiceState)

    graph.add_node("check_member", check_member)
    graph.add_node("transcribe", transcribe)
    graph.add_node("save_user_message", save_user_message_node)
    graph.add_node("generate_reply", generate_reply_node)
    graph.add_node("synthesize", synthesize)

    graph.add_edge(START, "check_member")
    graph.add_edge("check_member", "transcribe")
    graph.add_conditional_edges(
        "transcribe", route_after_transcribe, ["save_user_message", END]
    )
    graph.add_edge("save_user_message", "generate_reply")
    graph.add_edge("generate_reply", "synthesize")
    graph.add_edge("synthesize", END)

    return graph.compile()


# Граф без стану між запитами, тому компілюємо один раз.
voice_graph = build_voice_graph()
