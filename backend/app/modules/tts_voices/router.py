from fastapi import APIRouter, Depends, HTTPException, Response, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.redis import get_redis
from app.modules.companions.models import CompanionGender
from app.modules.sessions.dependencies import get_current_user
from app.modules.tts_voices import service
from app.modules.tts.service import TtsKeyNotConfigured, TtsRequestFailed
from app.modules.tts_voices.schemas import TtsVoiceRead, VoicePreviewRequest
from app.modules.users.schemas import UserRead

router = APIRouter(prefix="/tts-voices", tags=["tts-voices"])


@router.get("", response_model=list[TtsVoiceRead])
async def list_voices(
    gender: CompanionGender | None = None,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Голоси для вибору в персонажі (лише видимі), за назвою. ?gender=female|male
    залишає голоси однієї статі: персонажу можна обрати лише голос своєї статі."""
    return await service.get_listed_voices(db, gender=gender)


# TTS_FORMAT -> Content-Type відповіді зі зразком
AUDIO_MIME = {"mp3": "audio/mpeg", "opus": "audio/ogg", "wav": "audio/wav"}


@router.post(
    "/{code}/preview",
    response_class=Response,
    responses={200: {"content": {"audio/mpeg": {}}, "description": "Зразок голосу"}},
)
async def preview_voice(
    code: str,
    data: VoicePreviewRequest,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    """Короткий зразок голосу з інтонацією (для прослуховування в конструкторі персонажа).
    Відповідь: аудіо у форматі TTS_FORMAT; однакові зразки беруться з кешу Redis."""
    try:
        audio = await service.preview_voice(
            db, redis=redis, code=code, intonation=data.intonation
        )
    except service.VoiceNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Voice not found")
    except TtsKeyNotConfigured:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Speech synthesis is not configured")
    except TtsRequestFailed:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Speech synthesis failed")
    return Response(content=audio, media_type=AUDIO_MIME[settings.tts_format])
