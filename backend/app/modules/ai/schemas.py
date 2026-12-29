from typing import Literal

from pydantic import BaseModel, Field


class AIChatMessage(BaseModel):
    """Одне повідомлення діалогу, яке передаємо моделі."""

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)


class WordTranslation(BaseModel):
    """Результат перекладу слова для словника (заповнює модель).
    Перше поле: чи слово взагалі з мови, яку вчить користувач (інакше не зберігаємо)."""

    is_word_lang: bool = Field(
        description="True if the word is a word of the expected word language "
        "(judging by the word and the sentence). False if it is a word of another "
        "language, e.g. the learner's native language."
    )
    lemma: str = Field(
        default="",
        description="Base (dictionary) form of the word in its language, in lowercase, "
        "e.g. running -> run, mice -> mouse; only German nouns are capitalized: "
        "Häuser -> Haus. Empty if is_word_lang is false.",
    )
    translation: str = Field(
        default="",
        description="Short translation of the word into the target language, "
        "in the meaning used in the context sentence; 1-3 variants separated by commas. "
        "Empty if is_word_lang is false.",
    )
