from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Companion(Base):
    """Персонаж-співрозмовник користувача (з ким він розмовляє в чатах).

    У користувача може бути багато персонажів, але активний (той, хто відповідає
    в усіх чатах) завжди рівно один: це гарантує частковий унікальний індекс.
    """

    __tablename__ = "companions"
    __table_args__ = (
        # Не більше одного активного персонажа на користувача
        Index(
            "uq_companions_user_id_active",
            "user_id",
            unique=True,
            postgresql_where=text("is_active"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    # Ім'я персонажа, підставляється в промпт ("Elsa")
    name: Mapped[str] = mapped_column(String(50))
    is_active: Mapped[bool] = mapped_column(
        Boolean, server_default=text("false"), default=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
