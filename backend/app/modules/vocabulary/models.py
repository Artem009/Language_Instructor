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


class ReviewRating(IntEnum):
    """Оцінка відповіді в картках (як Rating у бібліотеці fsrs)."""

    AGAIN = 1  # «Не знаю»
    HARD = 2  # «Важко»
    GOOD = 3  # «Знаю»
    EASY = 4  # «Легко»


class Vocabulary(Base):
    """Слово в особистому словнику користувача + стан його повторення (FSRS)."""

    __tablename__ = "vocabulary"
    __table_args__ = (
        # Одне слово однієї мови один раз у словнику користувача ("gift" en і
        # "gift" de різні слова). Індекс також покриває пошук усіх слів
        # користувача (user_id стоїть першим).
        UniqueConstraint(
            "user_id", "word", "word_lang", name="uq_vocabulary_user_id_word_word_lang"
        ),
        # Картки до повторення окремо для кожної мови:
        # WHERE user_id = :id AND word_lang = :lang AND due <= now()
        Index("ix_vocabulary_user_id_word_lang_due", "user_id", "word_lang", "due"),
        CheckConstraint("state IN (1, 2, 3)", name="ck_vocabulary_state"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    # Слово мовою word_lang (базова форма; у нижньому регістрі, крім німецьких іменників: Haus)
    word: Mapped[str] = mapped_column(String(100))
    # Мова слова = мова, яку користувач вивчав, коли додав слово (код ISO 639-1 з languages)
    word_lang: Mapped[str] = mapped_column(String(8))
    # Мова перекладу = рідна мова користувача на момент додавання (код з languages)
    translation_lang: Mapped[str] = mapped_column(String(8))
    # Переклад мовою translation_lang; генерує AI перед додаванням.
    # Без перекладу слово не зберігаємо (інакше порожній зворот картки).
    translation: Mapped[str] = mapped_column(Text)
    # Речення з чату, в якому трапилось слово
    context: Mapped[str | None] = mapped_column(Text)
    # Активні слова персонаж вплітає в розмову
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


class VocabularyReview(Base):
    """Журнал відповідей у картках: кожна відповідь окремим рядком.

    Алгоритм його не читає. Потрібен для статистики й щоб згодом підлаштувати
    ваги FSRS під користувача (оптимізатору fsrs треба: слово, оцінка, час).
    """

    __tablename__ = "vocabulary_reviews"
    __table_args__ = (
        # Історія відповідей слова в хронологічному порядку
        Index("ix_vocabulary_reviews_word_id_reviewed_at", "word_id", "reviewed_at"),
        CheckConstraint("rating BETWEEN 1 AND 4", name="ck_vocabulary_reviews_rating"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    word_id: Mapped[int] = mapped_column(ForeignKey("vocabulary.id", ondelete="CASCADE"))
    # 1 Again «Не знаю», 2 Hard «Важко», 3 Good «Знаю», 4 Easy «Легко»
    rating: Mapped[int] = mapped_column(SmallInteger)
    reviewed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

