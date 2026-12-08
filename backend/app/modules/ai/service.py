from anthropic import APIError
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

from app.core.config import settings
from app.modules.ai.repository import AnthropicRepository
from app.modules.ai.schemas import AIChatMessage


class AIKeyNotConfigured(Exception):
    """У .env немає ANTHROPIC_API_KEY."""


class AIRequestFailed(Exception):
    """Запит до Anthropic не вдався (мережа, ліміти, невалідний ключ тощо)."""


async def generate_reply(
    *, messages: list[AIChatMessage], system: str | None = None
) -> str:
    """Надсилає діалог моделі й повертає текст її відповіді."""
    # ========================== GENERATE REPLY ==========================

    # ===================== CHECK API KEY =====================
    if not settings.anthropic_api_key:
        raise AIKeyNotConfigured

    # ===================== BUILD LANGCHAIN MESSAGES =====================
    lc_messages: list[BaseMessage] = [SystemMessage(content=system)] if system else []
    for m in messages:
        lc_messages.append(
            HumanMessage(content=m.content)
            if m.role == "user"
            else AIMessage(content=m.content)
        )

    # ===================== SEND TO ANTHROPIC =====================
    try:
        return await AnthropicRepository().send(messages=lc_messages)
    except APIError as exc:
        raise AIRequestFailed(str(exc)) from exc
