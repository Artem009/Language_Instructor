from langchain_anthropic import ChatAnthropic
from langchain_core.messages import BaseMessage

from app.core.config import settings

# Один клієнт на весь застосунок. Створюється при першому запиті,
# щоб застосунок стартував і без ANTHROPIC_API_KEY.
_llm: ChatAnthropic | None = None


def _get_llm() -> ChatAnthropic:
    global _llm
    if _llm is None:
        _llm = ChatAnthropic(
            model=settings.ai_model,
            api_key=settings.anthropic_api_key,
            max_tokens=settings.ai_max_tokens,
        )
    return _llm


class AnthropicRepository:
    """Єдине місце, яке звертається до API Anthropic (модель з AI_MODEL, ключ з ANTHROPIC_API_KEY).

    Помилки API (anthropic.APIError) не перехоплює: їх обробляє сервіс.
    """

    def __init__(self, llm: ChatAnthropic | None = None) -> None:
        self.llm = llm or _get_llm()

    async def send(self, *, messages: list[BaseMessage]) -> str:
        """Надсилає повідомлення моделі й повертає текст відповіді (без thinking-блоків)."""
        response = await self.llm.ainvoke(messages)
        return response.text
