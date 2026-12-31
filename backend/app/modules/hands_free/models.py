from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class HandsFreeSession(Base):
    """Одна сесія режиму розмови (вільні руки): від натискання «Почати» до «Стоп».

    Тривалість = (ended_at або, якщо сесію не закрили, last_activity_at) - started_at.
    З цих тривалостей рахуються хвилини режиму розмови за день (ліміт тарифу, статистика).
    """

    __tablename__ = "hands_free_sessions"
    __table_args__ = (
        # Сесії користувача за період (сума за день, статистика)
        Index("ix_hands_free_sessions_user_id_started_at", "user_id", "started_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    # NULL = чат уже видалено; час сесії лишається, інакше видалення чату обнуляло б ліміт
    room_id: Mapped[int | None] = mapped_column(ForeignKey("rooms.id", ondelete="SET NULL"))
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    # Остання активність: старт і кожна голосова репліка в цій сесії
    last_activity_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    # Коли натиснули «Стоп»; NULL = сесія відкрита (або вкладку закрили без «Стоп»)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
