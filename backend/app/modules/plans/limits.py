"""Спільна помилка «ліміт плану вичерпано» і її відповідь 429.

Сервіси кидають підкласи PlanLimitReached; обробник plan_limit_handler (підключений
у main.py) перетворює будь-який із них на 429 з однаковим описом:

{"detail": {"code": "daily_messages", "message": "...", "limit": 30, "used": 30,
            "unit": "messages", "plan": "free", "resets_at": "2026-12-19T00:00:00Z"}}
"""

from datetime import UTC, date, datetime, time, timedelta
from enum import StrEnum

from fastapi import Request, status
from fastapi.responses import JSONResponse


class LimitCode(StrEnum):
    """Який ліміт вичерпано (фронт показує текст за цим кодом)."""

    DAILY_MESSAGES = "daily_messages"
    DAILY_HANDS_FREE = "daily_hands_free"
    DICTIONARY_WORDS = "dictionary_words"


# Код ліміту -> (одиниця limit/used, текст англійською)
_LIMIT_INFO: dict[LimitCode, tuple[str, str]] = {
    LimitCode.DAILY_MESSAGES: ("messages", "Daily message limit reached"),
    LimitCode.DAILY_HANDS_FREE: ("seconds", "Daily hands-free limit reached"),
    LimitCode.DICTIONARY_WORDS: ("words", "Dictionary word limit reached"),
}


def today_utc() -> date:
    """Поточний день за UTC: межа денних лімітів (00:00 UTC)."""
    return datetime.now(UTC).date()


def next_daily_reset() -> datetime:
    """Коли скидаються денні ліміти: найближча північ за UTC."""
    tomorrow = today_utc() + timedelta(days=1)
    return datetime.combine(tomorrow, time.min, tzinfo=UTC)


class PlanLimitReached(Exception):
    """Ліміт плану вичерпано: нічого не збережено. Назовні 429."""

    code: LimitCode

    def __init__(self, *, limit: int, used: int, plan: str) -> None:
        super().__init__(f"{self.code} limit {limit} reached")
        self.limit = limit
        self.used = used
        # Код плану (plans.code), напр. "free"
        self.plan = plan

    @property
    def resets_at(self) -> datetime | None:
        """Денні ліміти скидаються опівночі UTC; словник не скидається (None)."""
        return None if self.code == LimitCode.DICTIONARY_WORDS else next_daily_reset()

    def to_detail(self) -> dict:
        unit, message = _LIMIT_INFO[self.code]
        resets_at = self.resets_at
        return {
            "code": self.code.value,
            "message": message,
            "limit": self.limit,
            "used": self.used,
            "unit": unit,
            "plan": self.plan,
            "resets_at": resets_at.isoformat().replace("+00:00", "Z") if resets_at else None,
        }


async def plan_limit_handler(request: Request, exc: PlanLimitReached) -> JSONResponse:
    """Будь-який PlanLimitReached -> 429 з описом ліміту."""
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={"detail": exc.to_detail()},
    )
