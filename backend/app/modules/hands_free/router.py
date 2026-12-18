from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.hands_free import service
from app.modules.hands_free.schemas import (
    HandsFreeStart,
    HandsFreeStarted,
    HandsFreeStop,
    HandsFreeUsage,
)
from app.modules.sessions.dependencies import get_current_session
from app.modules.sessions.schemas import CurrentSession

router = APIRouter(prefix="/hands-free", tags=["hands-free"])


def hands_free_limit_error(exc: service.HandsFreeLimitReached) -> HTTPException:
    """429: денний ліміт хвилин режиму розмови вичерпано."""
    return HTTPException(
        status.HTTP_429_TOO_MANY_REQUESTS,
        {
            "message": "Daily hands-free limit reached",
            "limit_seconds": exc.limit_seconds,
            "used_seconds_today": exc.used_seconds_today,
        },
    )


@router.post("/start", response_model=HandsFreeStarted, status_code=status.HTTP_201_CREATED)
async def start(
    data: HandsFreeStart,
    current: CurrentSession = Depends(get_current_session),
    db: AsyncSession = Depends(get_db),
):
    """Починає сесію режиму розмови. Повертає session_id (передавати в голосові
    запити й у /hands-free/stop), секунди за сьогодні й денний ліміт.
    404, якщо кімнати немає або користувач не учасник;
    429, якщо денний ліміт хвилин уже вичерпано (сесія не створюється)."""
    try:
        return await service.start_session(db, user_id=current.user_id, room_id=data.room_id)
    except service.HandsFreeRoomNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Room not found")
    except service.HandsFreeLimitReached as exc:
        raise hands_free_limit_error(exc)


@router.post("/stop", response_model=HandsFreeUsage)
async def stop(
    data: HandsFreeStop,
    current: CurrentSession = Depends(get_current_session),
    db: AsyncSession = Depends(get_db),
):
    """Завершує сесію режиму розмови, повертає секунди за сьогодні й ліміт.
    Повторний stop не помилка. 404, якщо сесії немає або вона чужа."""
    try:
        return await service.stop_session(db, user_id=current.user_id, session_id=data.session_id)
    except service.HandsFreeSessionNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Hands-free session not found")
