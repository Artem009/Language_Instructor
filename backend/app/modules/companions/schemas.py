from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CompanionRead(BaseModel):
    """Персонаж-співрозмовник користувача."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    name: str
    is_active: bool
    created_at: datetime
