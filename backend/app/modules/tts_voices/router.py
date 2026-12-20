from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.companions.models import CompanionGender
from app.modules.sessions.dependencies import get_current_user
from app.modules.tts_voices import service
from app.modules.tts_voices.schemas import TtsVoiceRead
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
