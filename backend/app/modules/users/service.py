from redis.asyncio import Redis
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    hash_password,
    verify_password,
)
from app.modules.sessions.redis_repository import SessionRedisRepository
from app.modules.sessions.schemas import SessionCacheData
from app.modules.sessions.service import create_session
from app.modules.users.models import User
from app.modules.users.redis_repository import UserRedisRepository
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserLogin, UserRead, UserRegister


class EmailAlreadyRegistered(Exception):
    pass


class InvalidCredentials(Exception):
    pass


async def register_user(db: AsyncSession, *, data: UserRegister) -> UserRead:
    # ========================== REGISTER ==========================

    # ===================== SAVE USER WITH HASHED PASSWORD =====================
    try:
        user = await UserRepository(db).add(
            user=User(
                name=data.name,
                email=data.email,
                password=hash_password(data.password),
            )
        )
        await db.commit()
    except IntegrityError as exc:  # унікальний індекс на email
        await db.rollback()
        raise EmailAlreadyRegistered from exc

    # ===================== RETURN USER WITHOUT PASSWORD =====================
    return UserRead(id=user.id, name=user.name, email=user.email)


async def login_user(db: AsyncSession, *, redis: Redis, data: UserLogin) -> str:
    """Перевіряє email і пароль, створює сесію (Postgres + кеш у Redis),
    повертає JWT з її id."""
    # ========================== LOGIN ==========================

    # ===================== FIND PASSWORD BY EMAIL =====================
    credentials = await UserRepository(db).get_password_by_email(email=data.email)

    # ===================== VERIFY PASSWORD =====================
    # Хеш перевіряємо завжди, навіть якщо користувача немає: однаковий час відповіді.
    password_ok = verify_password(
        data.password, credentials.password if credentials else DUMMY_PASSWORD_HASH
    )
    if credentials is None or not password_ok:
        raise InvalidCredentials

    # ===================== CREATE SESSION =====================
    session = await create_session(db, user_id=credentials.id)

    # ===================== GET USER WITHOUT PASSWORD =====================
    user = await UserRepository(db).get_by_id(user_id=credentials.id)

    # ===================== CACHE SESSION IN REDIS =====================
    await SessionRedisRepository(redis).set(
        session_id=session.id,
        data=SessionCacheData(user_id=credentials.id),
        expires_at=session.expires_at,
    )

    # ===================== CACHE USER IN REDIS (REFRESH TTL) =====================
    await UserRedisRepository(redis).set(user=user, expires_at=session.expires_at)

    # ===================== RETURN JWT WITH SESSION ID =====================
    return create_access_token(str(session.id))
