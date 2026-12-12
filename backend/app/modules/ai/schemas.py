from typing import Literal

from pydantic import BaseModel, Field


class AIChatMessage(BaseModel):
    """Одне повідомлення діалогу, яке передаємо моделі."""

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)


class WordTranslation(BaseModel):
    """Результат перекладу слова для словника (заповнює модель)."""

    lemma: str = Field(
        description="Base (dictionary) form of the word in its language, lowercase "
        "unless it is a proper noun or a German noun, e.g. running -> run, mice -> mouse."
    )
    translation: str = Field(
        description="Short translation of the word into the target language, "
        "in the meaning used in the context sentence; 1-3 variants separated by commas."
    )
