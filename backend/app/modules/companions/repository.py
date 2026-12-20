from sqlalchemy import delete, func, select, update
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

    async def get(self, *, user_id: int, companion_id: int) -> CompanionRead | None:
        """Персонаж користувача або None (немає такого або він чужий)."""
        companion = await self.db.scalar(
            select(Companion).where(
                Companion.id == companion_id, Companion.user_id == user_id
            )
        )
        return CompanionRead.model_validate(companion) if companion else None

    async def get_all(self, *, user_id: int) -> list[CompanionRead]:
        """Усі персонажі користувача в порядку створення."""
        result = await self.db.scalars(
            select(Companion)
            .where(Companion.user_id == user_id)
            .order_by(Companion.created_at, Companion.id)
        )
        return [CompanionRead.model_validate(c) for c in result.all()]

    async def get_active(self, *, user_id: int) -> CompanionRead | None:
        """Активний персонаж користувача або None."""
        companion = await self.db.scalar(
            select(Companion).where(
                Companion.user_id == user_id, Companion.is_active.is_(True)
            )
        )
        return CompanionRead.model_validate(companion) if companion else None

    async def get_newest(self, *, user_id: int) -> CompanionRead | None:
        """Найновіший персонаж користувача (кого активувати після видалення активного)."""
        companion = await self.db.scalar(
            select(Companion)
            .where(Companion.user_id == user_id)
            .order_by(Companion.created_at.desc(), Companion.id.desc())
            .limit(1)
        )
        return CompanionRead.model_validate(companion) if companion else None

    async def count(self, *, user_id: int) -> int:
        return await self.db.scalar(
            select(func.count()).select_from(Companion).where(Companion.user_id == user_id)
        )

    async def update(self, *, companion_id: int, changes: dict[str, object]) -> None:
        """Змінює передані колонки персонажа (без commit)."""
        if changes:
            await self.db.execute(
                update(Companion).where(Companion.id == companion_id).values(**changes)
            )

    async def deactivate_all(self, *, user_id: int) -> None:
        """Знімає позначку активного з усіх персонажів користувача (без commit)."""
        await self.db.execute(
            update(Companion)
            .where(Companion.user_id == user_id, Companion.is_active.is_(True))
            .values(is_active=False)
        )

    async def set_active(self, *, companion_id: int) -> None:
        """Робить персонажа активним (без commit). Перед цим потрібен deactivate_all:
        два активні персонажі не пропустить унікальний індекс."""
        await self.db.execute(
            update(Companion).where(Companion.id == companion_id).values(is_active=True)
        )

    async def delete(self, *, companion_id: int) -> None:
        """Видаляє персонажа (без commit)."""
        await self.db.execute(delete(Companion).where(Companion.id == companion_id))
