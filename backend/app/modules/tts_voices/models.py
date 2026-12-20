from sqlalchemy import Boolean, CheckConstraint, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class TtsVoice(Base):
    """Каталог голосів озвучення (Gemini TTS). Персонаж може мати лише голос своєї статі.

    is_listed = false: голос не показується в переліку для вибору, але персонаж,
    у якого він уже стоїть, ним говорить (як приховані мови в languages).
    """

    __tablename__ = "tts_voices"
    __table_args__ = (
        CheckConstraint("gender IN ('female', 'male')", name="ck_tts_voices_gender"),
    )

    # Назва голосу в Gemini ("Leda"), вона ж ключ для companions.voice
    code: Mapped[str] = mapped_column(String(32), primary_key=True)
    # female | male (CompanionGender)
    gender: Mapped[str] = mapped_column(String(16))
    # Характер звучання англійською, як у Google ("Youthful", "Warm")
    style: Mapped[str] = mapped_column(String(64))
    is_listed: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
