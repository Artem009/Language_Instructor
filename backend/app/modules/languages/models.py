from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Language(Base):
    """Каталог мов застосунку. Одна мова може бути і цільовою, і рідною:
    роль задають прапорці can_target / can_native."""

    __tablename__ = "languages"

    # Код ISO 639-1 (en, uk...), він же ключ для users і vocabulary
    code: Mapped[str] = mapped_column(String(8), primary_key=True)
    # Назва англійською, для промптів AI ("Ukrainian")
    name_en: Mapped[str] = mapped_column(String(64))
    # Назва самою мовою, для інтерфейсу ("Українська")
    name_native: Mapped[str] = mapped_column(String(64))
    # Чи можна обрати як мову, яку вивчаєш
    can_target: Mapped[bool] = mapped_column(Boolean, server_default="false")
    # Чи можна обрати як рідну мову (мову, яку розумієш)
    can_native: Mapped[bool] = mapped_column(Boolean, server_default="false")
