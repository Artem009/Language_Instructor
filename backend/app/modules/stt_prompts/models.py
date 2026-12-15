from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class SttPrompt(Base):
    """Підказка для розпізнавання мовлення (OpenAI STT `prompt`) для пари мов користувача.

    Текст написаний рідною мовою користувача: що він говорить мовою, яку вивчає,
    і рідною, і з якою схожою мовою їх не плутати. Для OpenAI це «попередній текст»,
    а не інструкція, тому в кінці корисно додати коротку фразу мовою навчання.
    Якщо рядка для пари немає, підказка не надсилається. Нові пари додаються в БД вручну.
    """

    __tablename__ = "stt_prompts"

    # Мова, яку користувач вивчає
    target_language: Mapped[str] = mapped_column(
        String(8), ForeignKey("languages.code", ondelete="CASCADE"), primary_key=True
    )
    # Рідна мова користувача (мовою якої написана підказка)
    native_language: Mapped[str] = mapped_column(
        String(8), ForeignKey("languages.code", ondelete="CASCADE"), primary_key=True
    )
    # Текст підказки
    prompt: Mapped[str] = mapped_column(Text)
