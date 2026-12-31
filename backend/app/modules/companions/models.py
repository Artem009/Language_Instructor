from datetime import datetime
from enum import StrEnum

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class CompanionGender(StrEnum):
    """Стать персонажа: від неї залежить граматика, якою він говорить про себе
    (у мовах з родами, напр. українській), а згодом і вибір голосу."""

    FEMALE = "female"
    MALE = "male"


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
        CheckConstraint("gender IN ('female', 'male')", name="ck_companions_gender"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    # Ім'я персонажа, підставляється в промпт ("Mariana")
    name: Mapped[str] = mapped_column(String(50))
    gender: Mapped[str] = mapped_column(
        String(16), server_default=CompanionGender.FEMALE.value
    )
    # Голос озвучення (tts_voices.code), лише голос статі персонажа
    voice: Mapped[str] = mapped_column(
        ForeignKey("tts_voices.code", onupdate="CASCADE"), index=True
    )
    # Характер (personalities.id): видимий або прихований, проставлений SQL-запитом
    personality_id: Mapped[int] = mapped_column(
        ForeignKey("personalities.id"), index=True
    )
    # Своя інтонація озвучення; NULL = personalities.default_intonation характеру
    intonation: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, server_default=text("false"), default=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
