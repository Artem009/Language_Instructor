from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.vocabulary.models import ReviewRating, VocabularyState


def _not_empty(v: str, field: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError(f"{field} must not be empty")
    return v


class VocabularyCreate(BaseModel):
    """Що надсилає попап при «Додати». Переклад генерує AI.
    Мови не передаються: слово мовою, яку користувач вивчає, переклад його рідною (з профілю)."""

    word: str = Field(min_length=1, max_length=100)
    # Речення з чату, де трапилось слово
    context: str | None = Field(default=None, max_length=2000)

    @field_validator("word")
    @classmethod
    def normalize_word(cls, v: str) -> str:
        # Регістр (Haus / run) вирішує сервіс: він залежить від мови
        return _not_empty(v, "word")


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
