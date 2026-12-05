import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.sessions.models import Session
from app.modules.sessions.repository import SessionRepository


async def create_session(db: AsyncSession, user_id: int) -> Session:
    """Створює сесію для користувача; термін дії = SESSION_TTL_DAYS."""
    now = datetime.now(timezone.utc)
    session = await SessionRepository(db).add(
        Session(
            user_id=user_id,
            created_at=now,
            expires_at=now + timedelta(days=settings.session_ttl_days),
        )
    )
    await db.commit()
    return session


async def delete_session(db: AsyncSession, session_id: uuid.UUID) -> bool:
    """Видаляє сесію. Повертає True, якщо вона існувала."""
    deleted = await SessionRepository(db).delete(session_id)
    await db.commit()
    return deleted
