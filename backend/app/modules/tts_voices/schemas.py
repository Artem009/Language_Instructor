from pydantic import BaseModel, ConfigDict, Field

from app.modules.companions.models import CompanionGender


class TtsVoiceRead(BaseModel):
    """Голос озвучення для вибору в персонажі."""

    model_config = ConfigDict(from_attributes=True)

    code: str
    gender: CompanionGender
    style: str
    is_listed: bool


class VoicePreviewRequest(BaseModel):
    """Інтонація для зразка (як у персонажа); без неї: запасний TTS_INSTRUCTIONS."""

    intonation: str | None = Field(default=None, max_length=500)
