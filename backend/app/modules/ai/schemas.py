from typing import Literal

from pydantic import BaseModel, Field


class AIChatMessage(BaseModel):
    """Одне повідомлення діалогу, яке передаємо моделі."""

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)
