from sqlalchemy import CheckConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Plan(Base):
    """Тарифний план і його ліміти.

    Ліміти зберігаються в БД (не в .env), щоб їх можна було змінювати без деплою
    (згодом з адмін-панелі). NULL у ліміті означає «без обмеження».
    """

    __tablename__ = "plans"
    __table_args__ = (
        CheckConstraint(
            "dictionary_words_limit IS NULL OR dictionary_words_limit >= 0",
            name="ck_plans_dictionary_words_limit",
        ),
        CheckConstraint(
            "daily_messages_limit IS NULL OR daily_messages_limit >= 0",
            name="ck_plans_daily_messages_limit",
        ),
        CheckConstraint(
            "daily_voice_minutes_limit IS NULL OR daily_voice_minutes_limit >= 0",
            name="ck_plans_daily_voice_minutes_limit",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Незмінний код плану для коду й API ("free", "pro")
    code: Mapped[str] = mapped_column(String(32), unique=True)
    # Назва для інтерфейсу ("Free", "Pro")
    name: Mapped[str] = mapped_column(String(64))
    # Скільки слів може бути у словнику одночасно (видалене слово звільняє місце)
    dictionary_words_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Скільки текстових повідомлень на день можна надіслати
    daily_messages_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Скільки хвилин голосу на день
    daily_voice_minutes_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
