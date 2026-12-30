from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import User
from app.modules.users.schemas import UserCredentials, UserRead


class UserRepository:
    """Доступ до таблиці users. Транзакціями (commit/rollback) керує сервіс."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, *, user_id: int) -> UserRead | None:
        """Користувач без пароля: пароль навіть не вибирається з БД."""
        row = (
            await self.db.execute(
                select(
                    User.id,
                    User.name,
                    User.email,
                    User.target_language,
                    User.native_language,
                    User.level,
                ).where(User.id == user_id)
            )
        ).one_or_none()
        return UserRead.model_validate(row) if row else None

    async def lock(self, *, user_id: int) -> None:
        """Блокує рядок користувача до кінця транзакції (SELECT ... FOR UPDATE):
        одночасні запити того самого користувача, що перевіряють ліміт, ідуть по черзі."""
        await self.db.execute(select(User.id).where(User.id == user_id).with_for_update())

    async def get_password_by_email(self, *, email: str) -> UserCredentials | None:
        """Лише id і хеш пароля (id потрібен, щоб після логіну створити сесію)."""
        row = (
            await self.db.execute(
                select(User.id, User.password).where(User.email == email)
            )
        ).one_or_none()
        return UserCredentials(id=row.id, password=row.password) if row else None

    async def add(self, *, user: User) -> User:
        """Додає користувача і робить flush, щоб отримати id (без commit)."""
        self.db.add(user)
        await self.db.flush()
        return user

    async def update(self, *, user_id: int, changes: dict[str, object]) -> None:
        """Змінює передані колонки користувача (без commit)."""
        if changes:
            await self.db.execute(
                update(User).where(User.id == user_id).values(**changes)
            )

    async def delete(self, *, user_id: int) -> None:
        """Видаляє користувача (без commit). Його сесії, словник, персонажів, лічильники
        й членство в кімнатах прибирає БД (ON DELETE CASCADE); самі кімнати ні."""
        await self.db.execute(delete(User).where(User.id == user_id))
