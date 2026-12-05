import uuid
from datetime import datetime, timedelta, timezone

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.sessions.models import Session
from app.modules.sessions.redis_repository import SessionRedisRepository
from app.modules.sessions.repository import SessionRepository


async def create_session(db: AsyncSession, *, user_id: int) -> Session:
    """Створює сесію для користувача; термін дії = SESSION_TTL_DAYS."""
    # ========================== CREATE SESSION ==========================

    # ===================== CALCULATE EXPIRATION DATE =====================
    now = datetime.now(timezone.utc)

    # ===================== SAVE SESSION =====================
    session = await SessionRepository(db).add(
        session=Session(
            user_id=user_id,
            created_at=now,
            expires_at=now + timedelta(days=settings.session_ttl_days),
        )
    )

    # ===================== COMMIT AND RETURN SESSION =====================
    await db.commit()
    return session


async def delete_session(
    db: AsyncSession, *, redis: Redis, session_id: uuid.UUID
) -> bool:
    """Видаляє сесію з Postgres і її ключ li:session:{id} з Redis.
    Ключ користувача li:user:{id} не чіпаємо: він згорить сам по TTL.
    Повертає True, якщо сесія існувала."""
    # ========================== DELETE SESSION ==========================

    # ===================== DELETE SESSION FROM POSTGRES =====================
    deleted = await SessionRepository(db).delete(session_id=session_id)
    await db.commit()

    # ===================== DELETE SESSION FROM REDIS =====================
    await SessionRedisRepository(redis).delete(session_id=session_id)

    # ===================== RETURN RESULT =====================
    return deleted
