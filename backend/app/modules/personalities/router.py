from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.companions.service import get_companions
from app.modules.personalities import service
from app.modules.personalities.schemas import PersonalityRead
from app.modules.sessions.dependencies import get_current_user
from app.modules.users.schemas import UserRead

router = APIRouter(prefix="/personalities", tags=["personalities"])


@router.get("", response_model=list[PersonalityRead])
async def list_personalities(
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Характери для вибору (is_listed) плюс поточні характери персонажів користувача,
    навіть приховані (їх можна лише показати як обрані, обрати для іншого не можна)."""
    companions = await get_companions(db, user_id=user.id)
    return await service.get_visible_personalities(
        db, include_ids=[c.personality_id for c in companions]
    )
