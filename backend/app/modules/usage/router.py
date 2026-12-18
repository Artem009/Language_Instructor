from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.sessions.dependencies import get_current_session
from app.modules.sessions.schemas import CurrentSession
from app.modules.usage import service
from app.modules.usage.schemas import UserStats, UserUsage

router = APIRouter(prefix="/users/me", tags=["usage"])


@router.get("/usage", response_model=UserUsage)
async def my_usage(
    current: CurrentSession = Depends(get_current_session),
    db: AsyncSession = Depends(get_db),
):
    """План поточного користувача й використання за сьогодні (UTC): повідомлення,
    секунди режиму розмови, слова в словнику; None у ліміті = без обмеження."""
    return await service.get_user_usage(db, user_id=current.user_id)


@router.get("/stats", response_model=UserStats)
async def my_stats(
    date_from: date | None = Query(None, alias="from", description="Перший день (YYYY-MM-DD); за замовчуванням 29 днів тому"),
    date_to: date | None = Query(None, alias="to", description="Останній день включно; за замовчуванням сьогодні"),
    tz: str = Query("UTC", description="Часовий пояс IANA для меж дня, напр. Europe/Kyiv"),
    current: CurrentSession = Depends(get_current_session),
    db: AsyncSession = Depends(get_db),
):
    """Статистика поточного користувача по днях: репліки користувача, відповіді Ельзи,
    секунди режиму розмови; кожен день періоду (без активності з нулями) і підсумки.
    422: невідомий часовий пояс, from пізніше to або період довший за 366 днів."""
    try:
        zone = ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Unknown time zone")
    # Типовий період: останні 30 днів по «сьогодні» в часовому поясі користувача.
    date_to = date_to or datetime.now(zone).date()
    date_from = date_from or date_to - timedelta(days=29)
    try:
        return await service.get_user_stats(
            db, user_id=current.user_id, date_from=date_from, date_to=date_to, tz=tz
        )
    except service.InvalidStatsRange:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"'from' must not be after 'to', at most {service.STATS_MAX_DAYS} days",
        )
