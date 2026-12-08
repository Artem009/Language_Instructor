from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.messages.models import MessageRole


def _strip_content(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("content must not be empty")
    return v


class SortOrder(StrEnum):
    ASC = "asc"
    DESC = "desc"


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)

    @field_validator("content")
    @classmethod
    def strip_content(cls, v: str) -> str:
        return _strip_content(v)


class MessageUpdate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)

    @field_validator("content")
    @classmethod
    def strip_content(cls, v: str) -> str:
        return _strip_content(v)


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    room_id: int
    user_id: int | None  # None для відповіді AI
    role: MessageRole
    content: str
    created_at: datetime


class MessageExchange(BaseModel):
    """Результат надсилання: повідомлення користувача і відповідь AI."""

    user_message: MessageRead
    assistant_message: MessageRead
