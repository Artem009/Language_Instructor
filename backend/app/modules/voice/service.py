from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.voice.graph import voice_graph
from app.modules.voice.schemas import VoiceConfig, VoiceExchange


class NoSpeechRecognized(Exception):
    """У записі не розпізнано мовлення: нічого не збережено."""


async def voice_message(
    db: AsyncSession,
    *,
    room_id: int,
    user_id: int,
    target_language: str,
    native_language: str,
    audio: bytes,
    mime: str,
    duration_seconds: float | None = None,
) -> VoiceExchange:
    """Голосове повідомлення: розпізнати, зберегти, відповісти через Claude, озвучити.

    Кроки виконує граф LangGraph (app/modules/voice/graph.py). Помилки летять далі:
    NotRoomMember, помилки STT (stt.service), TranscriptTooLong, AIReplyFailed
    (повідомлення користувача вже збережене), NoSpeechRecognized.
    Помилка TTS не ламає запит: відповідь повертається з audio = None.
    """
    # ========================== VOICE MESSAGE ==========================

    # ===================== RUN VOICE GRAPH =====================
    state = await voice_graph.ainvoke(
        {
            "room_id": room_id,
            "user_id": user_id,
            "target_language": target_language,
            "native_language": native_language,
            "audio": audio,
            "mime": mime,
            "duration_seconds": duration_seconds,
        },
        config={"configurable": {"db": db}},
    )

    # ===================== CHECK SPEECH WAS RECOGNIZED =====================
    if "user_message" not in state:
        raise NoSpeechRecognized

    # ===================== RETURN EXCHANGE =====================
    return VoiceExchange(
        user_message=state["user_message"],
        assistant_message=state["assistant_message"],
        audio=state.get("reply_audio"),
        audio_format=settings.tts_format,
    )


def get_voice_config() -> VoiceConfig:
    """Налаштування режиму вільних рук для фронтенду (з кореневого .env)."""
    return VoiceConfig(
        silence_ms=settings.voice_silence_ms,
        min_speech_ms=settings.voice_min_speech_ms,
        vad_threshold=settings.voice_vad_threshold,
    )
