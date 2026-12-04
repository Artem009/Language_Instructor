import uuid
from datetime import datetime, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_access_token
from app.modules.sessions.models import Session
from app.modules.users.models import User

_bearer = HTTPBearer(auto_error=False)


def _unauthorized() -> HTTPException:
    return HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        "Not authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Залежність: Authorization: Bearer <JWT> -> сесія з БД -> користувач.
    401, якщо токена немає, він невалідний, сесії немає або вона прострочена."""
    if credentials is None:
        raise _unauthorized()

    sid = decode_access_token(credentials.credentials)
    try:
        session_id = uuid.UUID(sid) if sid else None
    except ValueError:
        session_id = None
    if session_id is None:
        raise _unauthorized()

    session = await db.get(Session, session_id)
    if session is None or session.expires_at <= datetime.now(timezone.utc):
        raise _unauthorized()

    user = await db.get(User, session.user_id)
    if user is None:
        raise _unauthorized()
    return user
