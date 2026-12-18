from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.sessions.dependencies import get_current_session
from app.modules.sessions.schemas import CurrentSession
from app.modules.usage import service
from app.modules.usage.schemas import UserUsage

router = APIRouter(prefix="/users/me", tags=["usage"])


@router.get("/usage", response_model=UserUsage)
async def my_usage(
    current: CurrentSession = Depends(get_current_session),
    db: AsyncSession = Depends(get_db),
):
    """План поточного користувача й використання за сьогодні (UTC): повідомлення,
    секунди режиму розмови, слова в словнику; None у ліміті = без обмеження."""
    return await service.get_user_usage(db, user_id=current.user_id)
