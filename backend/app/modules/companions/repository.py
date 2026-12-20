from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.companions.models import Companion
from app.modules.companions.schemas import CompanionRead


class CompanionRepository:
    """Доступ до таблиці companions. Транзакціями (commit/rollback) керує сервіс."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def add(self, *, companion: Companion) -> CompanionRead:
        """Додає персонажа і робить flush, щоб отримати id (без commit)."""
        self.db.add(companion)
        await self.db.flush()
        await self.db.refresh(companion)
        return CompanionRead.model_validate(companion)

    async def get_active(self, *, user_id: int) -> CompanionRead | None:
        """Активний персонаж користувача або None."""
        companion = await self.db.scalar(
            select(Companion).where(
                Companion.user_id == user_id, Companion.is_active.is_(True)
            )
        )
        return CompanionRead.model_validate(companion) if companion else None
