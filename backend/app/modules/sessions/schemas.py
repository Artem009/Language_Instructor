from pydantic import BaseModel


class SessionCacheData(BaseModel):
    """Що лежить у Redis під ключем li:session:{session_id}.
    Об'єкт, а не голе число, щоб потім можна було додати поля."""

    user_id: int
