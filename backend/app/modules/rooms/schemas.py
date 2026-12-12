from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.rooms.models import VocabMode


def _strip_title(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("title must not be empty")
    return v


class RoomCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)

    @field_validator("title")
    @classmethod
    def strip_title(cls, v: str) -> str:
        return _strip_title(v)


class RoomUpdate(BaseModel):
    """Змінюється лише те, що передали: назва і/або режим тренування слів."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    vocab_mode: VocabMode | None = None

    @field_validator("title")
    @classmethod
    def strip_title(cls, v: str | None) -> str | None:
        return None if v is None else _strip_title(v)


class RoomRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    vocab_mode: VocabMode
    created_at: datetime
