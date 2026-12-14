from redis.asyncio import Redis
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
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


async def register_user(
    db: AsyncSession, *, redis: Redis, data: UserRegister
) -> tuple[UserRead, str]:
    """Створює користувача і одразу відкриває для нього сесію.
    Повертає користувача без пароля і JWT, як після логіну."""
    # ========================== REGISTER ==========================

    # ===================== SAVE USER WITH HASHED PASSWORD AND DEFAULT LANGUAGES =====================
    # Мови й рівень за замовчуванням беруться з .env; користувач змінить їх у профілі.
    try:
        user = await UserRepository(db).add(
            user=User(
                name=data.name,
                email=data.email,
                password=hash_password(data.password),
                target_language=settings.default_target_language,
                native_language=settings.default_native_language,
                level=settings.default_level,
            )
        )
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        # 23505 = порушення унікальності (email). Інше (напр. мови з .env немає
        # в таблиці languages) не ховаємо під "email зайнятий".
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise EmailAlreadyRegistered from exc
        raise

    # ===================== START SESSION (AUTO LOGIN) =====================
    user_read = UserRead.model_validate(user)
    token = await start_session(db, redis=redis, user=user_read)

    # ===================== RETURN USER AND JWT =====================
    return user_read, token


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

    # ===================== GET USER WITHOUT PASSWORD =====================
    user = await UserRepository(db).get_by_id(user_id=credentials.id)

    # ===================== START SESSION AND RETURN JWT =====================
    return await start_session(db, redis=redis, user=user)


async def start_session(db: AsyncSession, *, redis: Redis, user: UserRead) -> str:
    """Спільне для логіну і реєстрації: створює сесію (Postgres + кеш у Redis),
    повертає JWT з її id."""
    # ========================== START SESSION ==========================

    # ===================== CREATE SESSION =====================
    session = await create_session(db, user_id=user.id)

    # ===================== CACHE SESSION IN REDIS =====================
    await SessionRedisRepository(redis).set(
        session_id=session.id,
        data=SessionCacheData(user_id=user.id),
        expires_at=session.expires_at,
    )

    # ===================== CACHE USER IN REDIS (REFRESH TTL) =====================
    await UserRedisRepository(redis).set(user=user, expires_at=session.expires_at)

    # ===================== RETURN JWT WITH SESSION ID =====================
    return create_access_token(str(session.id))


async def get_user(db: AsyncSession, *, user_id: int) -> UserRead | None:
    """Користувач без пароля або None, якщо такого немає."""
    return await UserRepository(db).get_by_id(user_id=user_id)
