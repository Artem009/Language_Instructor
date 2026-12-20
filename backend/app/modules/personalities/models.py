from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Personality(Base):
    """Характер персонажа: текст для AI, який вставляється в шаблон промпту
    (app/modules/ai/prompts.py, плейсхолдер {personality}).

    is_listed = false: характер не показується в переліку для вибору, але персонаж,
    у якого він уже стоїть (напр. проставлений SQL-запитом), ним працює.
    Текст пишеться нейтрально щодо статі: стать підставляє шаблон.
    """

    __tablename__ = "personalities"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Стабільний ключ для сідів і SQL ("friend")
    code: Mapped[str] = mapped_column(String(50), unique=True)
    # Назва для інтерфейсу ("Друг")
    name: Mapped[str] = mapped_column(String(100))
    # Короткий опис для користувача
    description: Mapped[str] = mapped_column(Text)
    # Текст характеру для AI (англійською); може містити плейсхолдери шаблону
    prompt: Mapped[str] = mapped_column(Text)
    # Інтонація озвучення за замовчуванням (англійською: тон, темп, емоція) для
    # персонажів з цим характером; персонаж може задати свою (companions.intonation)
    default_intonation: Mapped[str] = mapped_column(Text)
    is_listed: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
