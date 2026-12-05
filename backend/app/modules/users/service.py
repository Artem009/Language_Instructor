from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    hash_password,
    verify_password,
)
from app.modules.sessions.service import create_session
from app.modules.users.models import User
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserLogin, UserRead, UserRegister


class EmailAlreadyRegistered(Exception):
    pass


class InvalidCredentials(Exception):
    pass


async def register_user(db: AsyncSession, data: UserRegister) -> UserRead:
    try:
        user = await UserRepository(db).add(
            User(
                name=data.name,
                email=data.email,
                password=hash_password(data.password),
            )
        )
        await db.commit()
    except IntegrityError as exc:  # унікальний індекс на email
        await db.rollback()
        raise EmailAlreadyRegistered from exc
    return UserRead(id=user.id, name=user.name, email=user.email)


async def login_user(db: AsyncSession, data: UserLogin) -> str:
    """Перевіряє email і пароль, створює сесію, повертає JWT з її id."""
    credentials = await UserRepository(db).get_password_by_email(data.email)
    # Хеш перевіряємо завжди, навіть якщо користувача немає: однаковий час відповіді.
    password_ok = verify_password(
        data.password, credentials.password if credentials else DUMMY_PASSWORD_HASH
    )
    if credentials is None or not password_ok:
        raise InvalidCredentials
    session = await create_session(db, credentials.id)
    return create_access_token(str(session.id))
