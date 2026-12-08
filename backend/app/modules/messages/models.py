from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class MessageRole(StrEnum):
    """Хто автор повідомлення: користувач чи AI."""

    USER = "user"
    ASSISTANT = "assistant"


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        # Історія кімнати в хронологічному порядку
        Index("ix_messages_room_id_created_at", "room_id", "created_at"),
        CheckConstraint("role IN ('user', 'assistant')", name="ck_messages_role"),
        # Повідомлення користувача має автора, відповідь AI автора не має.
        CheckConstraint(
            "(role = 'user' AND user_id IS NOT NULL)"
            " OR (role = 'assistant' AND user_id IS NULL)",
            name="ck_messages_role_author",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("rooms.id", ondelete="CASCADE"))
    # NULL для відповідей AI (role = assistant)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[str] = mapped_column(String(16), server_default=MessageRole.USER.value)
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
