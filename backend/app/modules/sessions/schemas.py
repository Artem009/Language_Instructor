import uuid

from pydantic import BaseModel


class SessionCacheData(BaseModel):
    """Що лежить у Redis під ключем li:session:{session_id}.
    Об'єкт, а не голе число, щоб потім можна було додати поля."""

    user_id: int


class CurrentSession(BaseModel):
    """Поточна (перевірена) сесія запиту."""

    session_id: uuid.UUID
    user_id: int
