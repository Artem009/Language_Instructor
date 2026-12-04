from sqlalchemy import select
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
from app.modules.users.schemas import UserLogin, UserRegister


class EmailAlreadyRegistered(Exception):
    pass


class InvalidCredentials(Exception):
    pass


async def register_user(db: AsyncSession, data: UserRegister) -> User:
    user = User(
        name=data.name,
        email=data.email,
        password=hash_password(data.password),
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError as exc:  # унікальний індекс на email
        await db.rollback()
        raise EmailAlreadyRegistered from exc
    await db.refresh(user)
    return user


async def login_user(db: AsyncSession, data: UserLogin) -> str:
    """Перевіряє email і пароль, створює сесію, повертає JWT з її id."""
    user = await db.scalar(select(User).where(User.email == data.email))
    # Хеш перевіряємо завжди, навіть якщо користувача немає: однаковий час відповіді.
    password_ok = verify_password(
        data.password, user.password if user else DUMMY_PASSWORD_HASH
    )
    if user is None or not password_ok:
        raise InvalidCredentials
    session = await create_session(db, user.id)
    return create_access_token(str(session.id))
