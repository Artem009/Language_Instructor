from datetime import date

from sqlalchemy import CheckConstraint, Date, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class DailyUsage(Base):
    """Скільки користувач використав за день (UTC), для денних лімітів тарифу.

    Один рядок на користувача й день, створюється при першому повідомленні дня.
    Хвилини режиму розмови тут не рахуються: вони в hands_free_sessions.
    """

    __tablename__ = "daily_usage"
    __table_args__ = (
        CheckConstraint("messages_count >= 0", name="ck_daily_usage_messages_count"),
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    # День за UTC
    date: Mapped[date] = mapped_column(Date, primary_key=True)
    # Скільки повідомлень надіслано за день (текст і голос з кнопки мікрофона)
    messages_count: Mapped[int] = mapped_column(Integer, server_default="0")
