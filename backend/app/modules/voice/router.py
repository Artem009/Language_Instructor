import base64

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.modules.hands_free.router import hands_free_limit_error
from app.modules.hands_free.service import HandsFreeLimitReached, HandsFreeSessionNotActive
from app.modules.messages.router import ai_reply_failed_error, messages_limit_error
from app.modules.messages.service import AIReplyFailed, NotRoomMember
from app.modules.sessions.dependencies import get_current_session, get_current_user
from app.modules.stt.service import (
    AudioEmpty,
    AudioTooLarge,
    AudioTooLong,
    SttKeyNotConfigured,
    SttRequestFailed,
    UnsupportedAudioFormat,
)
from app.modules.usage.service import DailyMessagesLimitReached
from app.modules.users.schemas import UserRead
from app.modules.voice import service
from app.modules.voice.graph import TranscriptTooLong
from app.modules.voice.schemas import VoiceConfig, VoiceExchangeResponse

router = APIRouter(prefix="/rooms/{room_id}/voice", tags=["voice"])
# Налаштування голосу, не прив'язані до кімнати (GET /voice/config).
config_router = APIRouter(prefix="/voice", tags=["voice"])

# TTS_FORMAT -> MIME-тип для браузера (data:<mime>;base64,... або Blob).
AUDIO_MIME = {
    "mp3": "audio/mpeg",
    "opus": "audio/ogg",
    "wav": "audio/wav",
}


@router.post("", response_model=VoiceExchangeResponse, status_code=status.HTTP_201_CREATED)
async def voice_message(
    room_id: int,
    audio: UploadFile = File(..., description="Запис голосу (webm/opus з MediaRecorder тощо)"),
    duration_seconds: float | None = Form(None, description="Тривалість запису за таймером клієнта"),
    hands_free_session_id: int | None = Form(
        None, description="id сесії режиму розмови (з POST /hands-free/start); без нього це кнопка мікрофона"
    ),
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Голосове повідомлення (multipart/form-data): розпізнати, зберегти, відповідь AI, озвучити.

    Повертає обидва повідомлення й аудіо відповіді в base64 (None, якщо TTS не вдався).
    Помилки:
    - 404 кімнати немає або користувач не учасник;
    - 429 денний ліміт повідомлень плану вичерпано (лише кнопка мікрофона, без
      hands_free_session_id; перевіряється до STT, нічого не збережено);
    - 409 hands_free_session_id не відкрита сесія цього користувача в цій кімнаті;
    - 429 денний ліміт хвилин режиму розмови вичерпано (з hands_free_session_id;
      сесія закривається, нічого не збережено);
    - 413 файл більший за VOICE_MAX_AUDIO_MB;
    - 415 невідомий формат аудіо;
    - 422 порожній файл, запис довший за VOICE_MAX_DURATION_SECONDS, тиша (нічого не розпізнано)
      або розпізнаний текст задовгий; нічого не збережено;
    - 503 немає OPENAI_API_KEY (нічого не збережено) або ANTHROPIC_API_KEY;
    - 502 збій OpenAI STT (нічого не збережено) або Claude.
    Для помилок AI (502/503 з "user_message" у detail) повідомлення користувача вже збережене:
    фронт може повторити відповідь через POST /rooms/{room_id}/messages/reply.
    """
    # Не читаємо в пам'ять завеликий файл (сервіс перевіряє розмір ще раз).
    if audio.size is not None and audio.size > settings.voice_max_audio_mb * 1024 * 1024:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "Audio file is too large")
    data = await audio.read()
    try:
        result = await service.voice_message(
            db,
            room_id=room_id,
            user_id=user.id,
            target_language=user.target_language,
            native_language=user.native_language,
            audio=data,
            mime=audio.content_type or "",
            duration_seconds=duration_seconds,
            hands_free_session_id=hands_free_session_id,
        )
    except NotRoomMember:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Room not found")
    except DailyMessagesLimitReached as exc:
        raise messages_limit_error(exc)
    except HandsFreeSessionNotActive:
        raise HTTPException(status.HTTP_409_CONFLICT, "Hands-free session is not active")
    except HandsFreeLimitReached as exc:
        raise hands_free_limit_error(exc)
    except AudioTooLarge:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "Audio file is too large")
    except UnsupportedAudioFormat:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Unsupported audio format")
    except AudioEmpty:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Audio is empty")
    except AudioTooLong:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Audio is too long")
    except service.NoSpeechRecognized:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "No speech recognized")
    except TranscriptTooLong:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Transcript is too long")
    except SttKeyNotConfigured:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Speech recognition is not configured")
    except SttRequestFailed:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Speech recognition failed")
    except AIReplyFailed as exc:
        raise ai_reply_failed_error(exc)

    has_audio = result.audio is not None
    return VoiceExchangeResponse(
        user_message=result.user_message,
        assistant_message=result.assistant_message,
        audio_base64=base64.b64encode(result.audio).decode() if has_audio else None,
        audio_mime=AUDIO_MIME.get(result.audio_format) if has_audio else None,
    )


@config_router.get("/config", response_model=VoiceConfig, dependencies=[Depends(get_current_session)])
async def voice_config():
    """Налаштування режиму вільних рук (VAD у браузері) з кореневого .env.

    Лише для залогінених (401 без валідного токена).
    """
    return service.get_voice_config()
