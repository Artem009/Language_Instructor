from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.languages import service
from app.modules.languages.schemas import LanguageRead
from app.modules.sessions.dependencies import get_current_user
from app.modules.users.schemas import UserRead

router = APIRouter(prefix="/languages", tags=["languages"])


@router.get("", response_model=list[LanguageRead])
async def list_languages(
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Мови для вибору в профілі: доступні хоча б в одній ролі, плюс поточні мови
    користувача, навіть якщо вони приховані (прапорці для них false: показати можна
    лише як вибрані, обрати заново не можна). Інші приховані мови сюди не потрапляють."""
    return await service.get_public_languages(
        db, include_codes=[user.target_language, user.native_language]
    )
