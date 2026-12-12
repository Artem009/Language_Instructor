from datetime import datetime
from enum import IntEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class VocabularyState(IntEnum):
    """Стан слова в алгоритмі повторення FSRS (як State у бібліотеці fsrs)."""

    LEARNING = 1  # нове слово, вивчається короткими кроками
    REVIEW = 2  # вивчене, на звичайних повтореннях
    RELEARNING = 3  # забув, вчу знову


class Vocabulary(Base):
    """Слово в особистому словнику користувача + стан його повторення (FSRS)."""

    __tablename__ = "vocabulary"
    __table_args__ = (
        # Одне слово один раз у словнику користувача. Цей індекс також
        # покриває пошук усіх слів користувача (user_id стоїть першим).
        UniqueConstraint("user_id", "word", name="uq_vocabulary_user_id_word"),
        # Картки до повторення: WHERE user_id = :id AND due <= now()
        Index("ix_vocabulary_user_id_due", "user_id", "due"),
        CheckConstraint("state IN (1, 2, 3)", name="ck_vocabulary_state"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    # Слово англійською (базова форма, у нижньому регістрі)
    word: Mapped[str] = mapped_column(String(100))
    # Переклад українською; заповнює AI при додаванні (крок 3)
    translation: Mapped[str | None] = mapped_column(Text)
    # Речення з чату, в якому трапилось слово
    context: Mapped[str | None] = mapped_column(Text)
    # Активні слова Ельза вплітає в розмову
    is_active: Mapped[bool] = mapped_column(Boolean, server_default="false")

    # ===== Повторення (FSRS) =====
    state: Mapped[int] = mapped_column(
        SmallInteger, server_default=str(VocabularyState.LEARNING.value)
    )
    # Крок у Learning/Relearning; NULL у Review
    step: Mapped[int | None] = mapped_column(SmallInteger)
    # Стабільність S у днях; NULL, поки слово не повторювали
    stability: Mapped[float | None] = mapped_column(Float)
    # Складність D від 1 до 10
    difficulty: Mapped[float | None] = mapped_column(Float)
    # Коли повторювати; нове слово одразу потрапляє в картки
    due: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    last_review: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reps: Mapped[int] = mapped_column(Integer, server_default="0")
    lapses: Mapped[int] = mapped_column(Integer, server_default="0")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
