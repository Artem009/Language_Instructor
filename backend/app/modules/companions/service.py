from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.companions.models import Companion
from app.modules.companions.repository import CompanionRepository
from app.modules.companions.schemas import CompanionRead

# Перший персонаж кожного користувача (створюється при реєстрації і міграцією для наявних)
DEFAULT_COMPANION_NAME = "Elsa"


async def create_default_companion(db: AsyncSession, *, user_id: int) -> CompanionRead:
    """Створює користувачу активного персонажа за замовчуванням (Ельза). Без commit:
    викликається в транзакції реєстрації."""
    return await CompanionRepository(db).add(
        companion=Companion(user_id=user_id, name=DEFAULT_COMPANION_NAME, is_active=True)
    )


async def get_active_companion(db: AsyncSession, *, user_id: int) -> CompanionRead | None:
    """Активний персонаж користувача або None, якщо його немає."""
    return await CompanionRepository(db).get_active(user_id=user_id)
