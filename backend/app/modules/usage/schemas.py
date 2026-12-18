from datetime import datetime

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
