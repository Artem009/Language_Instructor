import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.companions.models import CompanionGender

COMPANION_NAME_MAX_LENGTH = 50
INTONATION_MAX_LENGTH = 500


# Ім'я: слова з літер будь-якої абетки (Mariana, Олеся, Jean-Luc, O'Neil, Mary Ann),
# між словами один пробіл, дефіс або апостроф. Без цифр, дужок і службових символів:
# ім'я підставляється в промпт.
_NAME_PATTERN = re.compile(r"^[^\W\d_]+(?:[ '’-][^\W\d_]+)*$")


def _normalize_name(v: str) -> str:
    """Обрізає пробіли, стискає кілька пробілів в один і перевіряє формат імені."""
    v = " ".join(v.split())
    if not v:
        raise ValueError("name must not be empty")
    if not _NAME_PATTERN.match(v):
        raise ValueError(
            "name may contain only letters, single spaces, hyphens and apostrophes"
        )
    return v


def _normalize_intonation(v: str | None) -> str | None:
    """Обрізає пробіли; порожній рядок = None (інтонація з характеру)."""
    if v is None:
        return None
    v = " ".join(v.split())
    return v or None


class CompanionCreate(BaseModel):
    """Новий персонаж (створюється неактивним). Без імені (або null) отримує ім'я
    за замовчуванням для своєї статі (DEFAULT_COMPANION_NAMES)."""

    name: str | None = Field(default=None, min_length=1, max_length=COMPANION_NAME_MAX_LENGTH)
    gender: CompanionGender = CompanionGender.FEMALE
    # Голос з GET /tts-voices тієї самої статі; без нього: голос за замовчуванням для статі
    voice: str | None = Field(default=None, min_length=1, max_length=32)
    # Характер з GET /personalities (лише видимий); без нього: характер за замовчуванням
    personality_id: int | None = None
    # Своя інтонація озвучення англійською; без неї: інтонація за замовчуванням характеру
    intonation: str | None = Field(default=None, max_length=INTONATION_MAX_LENGTH)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, v: str | None) -> str | None:
        return None if v is None else _normalize_name(v)

    @field_validator("intonation")
    @classmethod
    def normalize_intonation(cls, v: str | None) -> str | None:
        return _normalize_intonation(v)


class CompanionUpdate(BaseModel):
    """Змінюється лише те, що передали."""

    name: str | None = Field(default=None, min_length=1, max_length=COMPANION_NAME_MAX_LENGTH)
    gender: CompanionGender | None = None
    # Якщо змінили стать без голосу, а поточний голос іншої статі, голос стає
    # голосом за замовчуванням для нової статі.
    voice: str | None = Field(default=None, min_length=1, max_length=32)
    # Видимий характер або той, що вже стоїть у персонажа (навіть прихований)
    personality_id: int | None = None
    # Своя інтонація; null або "" = скинути до інтонації характеру
    intonation: str | None = Field(default=None, max_length=INTONATION_MAX_LENGTH)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, v: str | None) -> str | None:
        return None if v is None else _normalize_name(v)

    @field_validator("intonation")
    @classmethod
    def normalize_intonation(cls, v: str | None) -> str | None:
        return _normalize_intonation(v)


class CompanionRead(BaseModel):
    """Персонаж-співрозмовник користувача."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    gender: CompanionGender
    voice: str
    personality_id: int
    # Своя інтонація або None (тоді діє default_intonation характеру)
    intonation: str | None
    is_active: bool
    created_at: datetime
