import base64

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.messages.service import NotRoomMember
from app.modules.sessions.dependencies import get_current_user
from app.modules.users.schemas import UserRead
from app.modules.voice import service
from app.modules.voice.schemas import VoiceExchangeResponse

router = APIRouter(prefix="/rooms/{room_id}/voice", tags=["voice"])

# TTS_FORMAT -> MIME-тип для браузера (data:<mime>;base64,... або Blob).
AUDIO_MIME = {
    "mp3": "audio/mpeg",
    "opus": "audio/ogg",
    "aac": "audio/aac",
    "flac": "audio/flac",
    "wav": "audio/wav",
    "pcm": "audio/L16",
}


@router.post("", response_model=VoiceExchangeResponse, status_code=status.HTTP_201_CREATED)
async def voice_message(
    room_id: int,
    audio: UploadFile = File(..., description="Запис голосу (webm/opus з MediaRecorder тощо)"),
    duration_seconds: float | None = Form(None, description="Тривалість запису за таймером клієнта"),
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Голосове повідомлення (multipart/form-data): розпізнати, зберегти, відповідь AI, озвучити.

    Повертає обидва повідомлення й аудіо відповіді в base64 (None, якщо TTS не вдався).
    """
    data = await audio.read()
    try:
        result = await service.voice_message(
            db,
            room_id=room_id,
            user_id=user.id,
            audio=data,
            mime=audio.content_type or "",
            duration_seconds=duration_seconds,
        )
    except NotRoomMember:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Room not found")

    has_audio = result.audio is not None
    return VoiceExchangeResponse(
        user_message=result.user_message,
        assistant_message=result.assistant_message,
        audio_base64=base64.b64encode(result.audio).decode() if has_audio else None,
        audio_mime=AUDIO_MIME.get(result.audio_format) if has_audio else None,
    )
