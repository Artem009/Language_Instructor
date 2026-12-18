from pydantic import BaseModel


class HandsFreeStart(BaseModel):
    room_id: int


class HandsFreeStop(BaseModel):
    session_id: int


class HandsFreeUsage(BaseModel):
    """Скільки часу в режимі розмови сьогодні (UTC) і денний ліміт плану."""

    # Сума тривалостей сесій за сьогодні, у секундах
    used_seconds_today: int
    # Денний ліміт у секундах; None = без обмеження
    limit_seconds: int | None


class HandsFreeStarted(HandsFreeUsage):
    # id нової сесії: фронт передає його в голосові запити й у /hands-free/stop
    session_id: int
