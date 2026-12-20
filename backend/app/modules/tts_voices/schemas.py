from pydantic import BaseModel, ConfigDict

from app.modules.companions.models import CompanionGender


class TtsVoiceRead(BaseModel):
    """Голос озвучення для вибору в персонажі."""

    model_config = ConfigDict(from_attributes=True)

    code: str
    gender: CompanionGender
    style: str
    is_listed: bool
