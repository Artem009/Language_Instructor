from typing import TypeVar

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from app.core.config import settings

# Один клієнт на весь застосунок. Створюється при першому запиті,
# щоб застосунок стартував і без ANTHROPIC_API_KEY.
_llm: ChatAnthropic | None = None
# Окремий клієнт для перекладу слів (модель з TRANSLATION_MODEL).
_translation_llm: ChatAnthropic | None = None

SchemaT = TypeVar("SchemaT", bound=BaseModel)


def _get_llm() -> ChatAnthropic:
    global _llm
    if _llm is None:
        _llm = ChatAnthropic(
            model=settings.ai_model,
            api_key=settings.anthropic_api_key,
            max_tokens=settings.ai_max_tokens,
        )
    return _llm


def _get_translation_llm() -> ChatAnthropic:
    global _translation_llm
    if _translation_llm is None:
        _translation_llm = ChatAnthropic(
            model=settings.translation_model,
            api_key=settings.anthropic_api_key,
        )
    return _translation_llm


class AnthropicRepository:
    """Єдине місце, яке звертається до API Anthropic (модель з AI_MODEL, ключ з ANTHROPIC_API_KEY).

    Помилки API (anthropic.APIError) не перехоплює: їх обробляє сервіс.
    """

    def __init__(self, llm: ChatAnthropic | None = None) -> None:
        self.llm = llm or _get_llm()

    @classmethod
    def for_translation(cls) -> "AnthropicRepository":
        """Репозиторій з моделлю для перекладу слів (TRANSLATION_MODEL)."""
        return cls(_get_translation_llm())

    async def send(self, *, messages: list[BaseMessage]) -> str:
        """Надсилає повідомлення моделі й повертає текст відповіді (без thinking-блоків)."""
        response = await self.llm.ainvoke(messages)
        return response.text

    async def send_structured(
        self, *, messages: list[BaseMessage], schema: type[SchemaT]
    ) -> SchemaT:
        """Надсилає повідомлення й повертає відповідь, уже заповнену в Pydantic-схему
        (LangChain with_structured_output: модель відповідає через tool use)."""
        return await self.llm.with_structured_output(schema).ainvoke(messages)
