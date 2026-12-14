from pydantic import BaseModel, ConfigDict


class LanguageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: str
    name_en: str
    name_native: str
    # Чи можна обрати як мову, яку вивчаєш / як рідну
    can_target: bool
    can_native: bool
