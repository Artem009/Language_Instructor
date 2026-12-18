from datetime import date, datetime

from pydantic import BaseModel

from app.modules.plans.schemas import PlanRead


class MessagesUsage(BaseModel):
    # Повідомлень за сьогодні (текст і голос з кнопки мікрофона)
    used: int
    # Денний ліміт; None = без обмеження
    limit: int | None


class HandsFreeDailyUsage(BaseModel):
    # Секунд у режимі розмови за сьогодні
    used_seconds: int
    # Денний ліміт у секундах; None = без обмеження
    limit_seconds: int | None


class DictionaryUsage(BaseModel):
    # Слів у словнику зараз (усіх мов)
    used: int
    # Скільки може бути; None = без обмеження
    limit: int | None


class UserUsage(BaseModel):
    """GET /users/me/usage: план і використання за сьогодні (UTC)."""

    plan: PlanRead
    messages: MessagesUsage
    hands_free: HandsFreeDailyUsage
    dictionary: DictionaryUsage
    # Коли скинуться денні ліміти (найближча північ UTC)
    resets_at: datetime


class DayStats(BaseModel):
    """Один день статистики (у часовому поясі запиту)."""

    date: date
    # Скільки реплік сказав користувач (текст, мікрофон, режим розмови)
    user_messages: int
    # Скільки відповідей дала Ельза
    assistant_messages: int
    # Секунд у режимі розмови
    hands_free_seconds: int


class StatsTotals(BaseModel):
    user_messages: int
    assistant_messages: int
    hands_free_seconds: int


class UserStats(BaseModel):
    """GET /users/me/stats: кожен день періоду (дні без активності з нулями) і підсумки."""

    date_from: date
    date_to: date
    tz: str
    days: list[DayStats]
    totals: StatsTotals
