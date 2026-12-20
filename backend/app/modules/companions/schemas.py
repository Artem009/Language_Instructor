from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

COMPANION_NAME_MAX_LENGTH = 50


def _strip_name(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("name must not be empty")
    return v


class CompanionCreate(BaseModel):
    """Новий персонаж (створюється неактивним)."""

    name: str = Field(min_length=1, max_length=COMPANION_NAME_MAX_LENGTH)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        return _strip_name(v)


class CompanionUpdate(BaseModel):
    """Змінюється лише те, що передали."""

    name: str | None = Field(default=None, min_length=1, max_length=COMPANION_NAME_MAX_LENGTH)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str | None) -> str | None:
        return None if v is None else _strip_name(v)


class CompanionRead(BaseModel):
    """Персонаж-співрозмовник користувача."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    is_active: bool
    created_at: datetime
