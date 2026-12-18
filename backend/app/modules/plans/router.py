from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.plans import service
from app.modules.plans.schemas import PlanRead
from app.modules.sessions.dependencies import get_current_session

router = APIRouter(prefix="/plans", tags=["plans"])


@router.get("", response_model=list[PlanRead], dependencies=[Depends(get_current_session)])
async def list_plans(db: AsyncSession = Depends(get_db)):
    """Усі тарифні плани з лімітами (для сторінки тарифів), у порядку id.
    None у ліміті = без обмеження. Лише для залогінених."""
    return await service.get_plans(db)
