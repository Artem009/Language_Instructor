import uuid
from datetime import datetime, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.redis import get_redis
from app.core.security import decode_access_token
from app.modules.sessions.redis_repository import SessionRedisRepository
from app.modules.sessions.repository import SessionRepository
from app.modules.sessions.schemas import CurrentSession, SessionCacheData
from app.modules.users.redis_repository import UserRedisRepository
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserRead

_bearer = HTTPBearer(auto_error=False)


def _unauthorized() -> HTTPException:
    return HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        "Not authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_session(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> CurrentSession:
    """Залежність: Authorization: Bearer <JWT> -> перевірена поточна сесія.
    Спершу Redis, при промаху Postgres (і дозапис у Redis).
    401, якщо токена немає, він невалідний, сесії немає або вона прострочена."""
    # ========================== GET CURRENT SESSION ==========================

    # ===================== DECODE TOKEN =====================
    if credentials is None:
        raise _unauthorized()

    sid = decode_access_token(credentials.credentials)
    try:
        session_id = uuid.UUID(sid) if sid else None
    except ValueError:
        session_id = None
    if session_id is None:
        raise _unauthorized()

    # ===================== GET SESSION FROM REDIS =====================
    session_cache = SessionRedisRepository(redis)
    cached_session = await session_cache.get(session_id=session_id)

    # ===================== ON MISS: GET SESSION FROM POSTGRES AND CACHE IT =====================
    if cached_session is None:
        session = await SessionRepository(db).get(session_id=session_id)
        if session is None or session.expires_at <= datetime.now(timezone.utc):
            raise _unauthorized()
        cached_session = SessionCacheData(user_id=session.user_id)
        await session_cache.set(
            session_id=session_id, data=cached_session, expires_at=session.expires_at
        )

    return CurrentSession(session_id=session_id, user_id=cached_session.user_id)


async def get_current_user(
    current_session: CurrentSession = Depends(get_current_session),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> UserRead:
    """Залежність: поточна сесія -> користувач (без пароля).
    Спершу Redis, при промаху Postgres (і дозапис у Redis)."""
    # ========================== GET CURRENT USER ==========================

    # ===================== GET USER FROM REDIS =====================
    user_cache = UserRedisRepository(redis)
    user = await user_cache.get(user_id=current_session.user_id)

    # ===================== ON MISS: GET USER FROM POSTGRES AND CACHE IT =====================
    if user is None:
        user = await UserRepository(db).get_by_id(user_id=current_session.user_id)
        if user is None:
            raise _unauthorized()
        # TTL до кінця найновішої сесії користувача
        latest_expires_at = await SessionRepository(db).get_latest_expires_at(
            user_id=user.id
        )
        if latest_expires_at is not None:
            await user_cache.set(user=user, expires_at=latest_expires_at)

    return user


async def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> UserRead | None:
    """Залежність для роутів, відкритих і без входу: немає токена -> None,
    є токен -> користувач (невалідний чи прострочений токен дає 401, як завжди)."""
    # ========================== GET OPTIONAL USER ==========================

    # ===================== NO TOKEN: ANONYMOUS =====================
    if credentials is None:
        return None

    # ===================== TOKEN: SAME CHECKS AS EVERYWHERE =====================
    current_session = await get_current_session(credentials=credentials, db=db, redis=redis)
    return await get_current_user(current_session=current_session, db=db, redis=redis)
