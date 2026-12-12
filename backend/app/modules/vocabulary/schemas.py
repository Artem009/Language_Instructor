from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.vocabulary.models import ReviewRating, VocabularyState


def _not_empty(v: str, field: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError(f"{field} must not be empty")
    return v


class VocabularyCreate(BaseModel):
    """Що надсилає попап при «Додати». Переклад генерує AI (крок 3)."""

    word: str = Field(min_length=1, max_length=100)
    # Коди мов ISO 639-1: en, de, uk...
    word_lang: str = Field(default="en", min_length=2, max_length=8)
    translation_lang: str = Field(default="uk", min_length=2, max_length=8)
    # Речення з чату, де трапилось слово
    context: str | None = Field(default=None, max_length=2000)

    @field_validator("word")
    @classmethod
    def normalize_word(cls, v: str) -> str:
        # У словнику слово зберігаємо в нижньому регістрі
        return _not_empty(v, "word").lower()

    # mode="before": спершу чистимо, потім перевіряємо довжину
    @field_validator("word_lang", "translation_lang", mode="before")
    @classmethod
    def normalize_lang(cls, v: object) -> object:
        return v.strip().lower() if isinstance(v, str) else v


class VocabularyUpdate(BaseModel):
    """Що можна змінити вручну. Змінюється лише те, що передали."""

    is_active: bool | None = None
    translation: str | None = Field(default=None, min_length=1, max_length=500)

    @field_validator("translation")
    @classmethod
    def strip_translation(cls, v: str | None) -> str | None:
        return None if v is None else _not_empty(v, "translation")


class VocabularyRead(BaseModel):
    """Слово у відповіді API: словник, попап, картки."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    word: str
    word_lang: str
    translation: str
    translation_lang: str
    context: str | None
    is_active: bool
    state: VocabularyState
    due: datetime
    reps: int
    lapses: int
    created_at: datetime


class VocabularyCard(BaseModel):
    """Внутрішня схема (не для API): стан FSRS слова для алгоритму повторення."""

    model_config = ConfigDict(from_attributes=True)

    state: VocabularyState
    step: int | None
    stability: float | None
    difficulty: float | None
    due: datetime
    last_review: datetime | None


class VocabularyReview(BaseModel):
    """Відповідь у картці: 1 «Не знаю», 2 «Важко», 3 «Знаю», 4 «Легко»."""

    rating: ReviewRating
