from anthropic import APIError
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

from app.core.config import settings
from app.modules.ai.schemas import AIChatMessage


class AIKeyNotConfigured(Exception):
    """У .env немає ANTHROPIC_API_KEY."""


class AIRequestFailed(Exception):
    """Запит до Anthropic не вдався (мережа, ліміти, невалідний ключ тощо)."""


_llm: ChatAnthropic | None = None


def _get_llm() -> ChatAnthropic:
    """Клієнт створюється при першому запиті, щоб застосунок стартував і без ключа."""
    global _llm
    if not settings.anthropic_api_key:
        raise AIKeyNotConfigured
    if _llm is None:
        _llm = ChatAnthropic(
            model=settings.ai_model,
            api_key=settings.anthropic_api_key,
            max_tokens=settings.ai_max_tokens,
        )
    return _llm


async def generate_reply(
    *, messages: list[AIChatMessage], system: str | None = None
) -> str:
    """Надсилає діалог моделі й повертає текст її відповіді."""
    # ========================== GENERATE REPLY ==========================

    # ===================== GET CLIENT (CHECK API KEY) =====================
    llm = _get_llm()

    # ===================== BUILD LANGCHAIN MESSAGES =====================
    lc_messages: list[BaseMessage] = [SystemMessage(content=system)] if system else []
    for m in messages:
        lc_messages.append(
            HumanMessage(content=m.content)
            if m.role == "user"
            else AIMessage(content=m.content)
        )

    # ===================== SEND REQUEST =====================
    try:
        response = await llm.ainvoke(lc_messages)
    except APIError as exc:
        raise AIRequestFailed(str(exc)) from exc

    # ===================== RETURN TEXT (WITHOUT THINKING BLOCKS) =====================
    return response.text
