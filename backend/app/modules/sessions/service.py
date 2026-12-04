import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.sessions.models import Session


async def create_session(db: AsyncSession, user_id: int) -> Session:
    """Створює сесію для користувача; термін дії = SESSION_TTL_DAYS."""
    now = datetime.now(timezone.utc)
    session = Session(
        user_id=user_id,
        created_at=now,
        expires_at=now + timedelta(days=settings.session_ttl_days),
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


async def delete_session(db: AsyncSession, session_id: uuid.UUID) -> bool:
    """Видаляє сесію. Повертає True, якщо вона існувала."""
    result = await db.execute(delete(Session).where(Session.id == session_id))
    await db.commit()
    return result.rowcount > 0
