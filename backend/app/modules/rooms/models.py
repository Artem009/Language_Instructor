from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class VocabMode(StrEnum):
    """Чи тренує персонаж слова зі словника в цьому чаті, і які саме."""

    OFF = "off"  # не вплітає слова, звичайна розмова
    AUTO = "auto"  # сама бере найслабші слова
    MANUAL = "manual"  # бере лише слова з галочкою «Тренувати в розмові»


class Room(Base):
    __tablename__ = "rooms"
    __table_args__ = (
        CheckConstraint(
            "vocab_mode IN ('off', 'auto', 'manual')", name="ck_rooms_vocab_mode"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    # Режим тренування слів у чаті; наявні чати отримують 'off'
    vocab_mode: Mapped[str] = mapped_column(
        String(16), server_default=VocabMode.OFF.value
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
