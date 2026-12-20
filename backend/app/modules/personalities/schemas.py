from pydantic import BaseModel, ConfigDict


class PersonalityRead(BaseModel):
    """Характер для вибору в персонажі (текст для AI назовні не віддається)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    description: str
    # Інтонація за замовчуванням: показати в інтерфейсі, поки персонаж не задав свою
    default_intonation: str
    is_listed: bool


class PersonalityPrompt(BaseModel):
    """Характер з текстом для AI (для побудови промпту)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    is_listed: bool
    prompt: str
    default_intonation: str
