from pydantic import BaseModel, ConfigDict


class PlanRead(BaseModel):
    """Тарифний план з лімітами. None у ліміті = без обмеження."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    # Скільки слів може бути у словнику одночасно
    dictionary_words_limit: int | None
    # Скільки текстових повідомлень на день
    daily_messages_limit: int | None
    # Скільки хвилин голосу на день
    daily_voice_minutes_limit: int | None
