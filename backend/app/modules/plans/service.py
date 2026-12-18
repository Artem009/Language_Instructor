from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.plans.repository import PlanRepository
from app.modules.plans.schemas import PlanRead


class UserPlanNotFound(Exception):
    """Користувача немає (план шукається за id користувача)."""


async def get_plans(db: AsyncSession) -> list[PlanRead]:
    """Усі тарифні плани з лімітами (для сторінки тарифів)."""
    plans = await PlanRepository(db).get_all()
    return [PlanRead.model_validate(plan) for plan in plans]


async def get_user_plan(db: AsyncSession, *, user_id: int) -> PlanRead:
    """План користувача з лімітами; нема користувача -> UserPlanNotFound."""
    plan = await PlanRepository(db).get_by_user_id(user_id=user_id)
    if plan is None:
        raise UserPlanNotFound(user_id)
    return PlanRead.model_validate(plan)
