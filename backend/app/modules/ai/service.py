from anthropic import APIError
from langchain_core.exceptions import OutputParserException
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from pydantic import ValidationError

from app.core.config import settings
from app.modules.ai.prompts import build_translation_prompt
from app.modules.ai.repository import AnthropicRepository
from app.modules.ai.schemas import AIChatMessage, WordTranslation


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


async def translate_word(
    *, word: str, word_lang: str, translation_lang: str, context: str | None
) -> WordTranslation:
    """Базова форма слова і переклад з урахуванням речення, де воно трапилось.
    Якщо слово не з мови word_lang, повертає is_word_lang=False з порожніми lemma і translation."""
    # ========================== TRANSLATE WORD ==========================

    # ===================== CHECK API KEY =====================
    if not settings.anthropic_api_key:
        raise AIKeyNotConfigured

    # ===================== BUILD PROMPT =====================
    system, user = build_translation_prompt(
        word=word,
        word_lang=word_lang,
        translation_lang=translation_lang,
        context=context,
    )
    lc_messages: list[BaseMessage] = [
        SystemMessage(content=system),
        HumanMessage(content=user),
    ]

    # ===================== SEND TO ANTHROPIC =====================
    try:
        result = await AnthropicRepository.for_translation().send_structured(
            messages=lc_messages, schema=WordTranslation
        )
    except (APIError, OutputParserException, ValidationError) as exc:
        raise AIRequestFailed(str(exc)) from exc

    # ===================== VALIDATE RESULT =====================
    if result is not None and not result.is_word_lang:
        return WordTranslation(is_word_lang=False)
    lemma = result.lemma.strip() if result else ""
    translation = result.translation.strip() if result else ""
    if not lemma or not translation:
        raise AIRequestFailed("Model returned an empty lemma or translation")
    return WordTranslation(is_word_lang=True, lemma=lemma, translation=translation)
