from pydantic import BaseModel

from app.modules.messages.schemas import MessageRead


class VoiceExchange(BaseModel):
    """Результат голосового повідомлення: обидва повідомлення й озвучена відповідь.

    audio = None, якщо озвучити не вдалося (тоді відповідь лише текстом).
    """

    user_message: MessageRead
    assistant_message: MessageRead
    audio: bytes | None
    audio_format: str
