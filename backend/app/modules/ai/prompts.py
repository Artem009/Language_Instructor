import re
from functools import lru_cache
from pathlib import Path

from app.core.config import settings

# Тексти персон лежать поруч: app/modules/ai/personas/<назва>.md
PERSONAS_DIR = Path(__file__).resolve().parent / "personas"

_PERSONA_NAME = re.compile(r"^[a-z0-9_-]+$")


# Плейсхолдери в тексті персони; значення беруться з профілю користувача.
USER_NAME_PLACEHOLDER = "{user_name}"
TARGET_LANGUAGE_PLACEHOLDER = "{target_language}"  # мова, яку вивчає (англійська назва з languages)
NATIVE_LANGUAGE_PLACEHOLDER = "{native_language}"  # рідна мова (англійська назва з languages)
LEVEL_PLACEHOLDER = "{level}"  # рівень CEFR: A1...C2


class PersonaNotFound(Exception):
    """AI_PERSONA у .env вказує на персону, файлу якої немає (або назва некоректна)."""


@lru_cache
def get_system_prompt() -> str | None:
    """Системний промпт співрозмовника: текст файлу персони з AI_PERSONA.

    Читається один раз (кеш до перезапуску застосунку). Порожній AI_PERSONA = без системного промпту.
    """
    # ========================== GET SYSTEM PROMPT ==========================

    # ===================== CHECK PERSONA IS SET =====================
    name = settings.ai_persona.strip()
    if not name:
        return None

    # ===================== VALIDATE PERSONA NAME =====================
    if not _PERSONA_NAME.match(name):
        raise PersonaNotFound(f"Некоректна назва персони AI_PERSONA={name!r}")

    # ===================== READ PERSONA FILE =====================
    path = PERSONAS_DIR / f"{name}.md"
    if not path.is_file():
        raise PersonaNotFound(f"Файл персони не знайдено: {path}")
    text = path.read_text(encoding="utf-8").strip()
    return text or None


def build_system_prompt(
    *, user_name: str, target_language: str, native_language: str, level: str
) -> str | None:
    """Системний промпт для конкретного користувача: плейсхолдери персони -> дані профілю.
    Мови передаються назвами англійською ("English", "Ukrainian"), бо персона англійською."""
    prompt = get_system_prompt()
    if not prompt:
        return None
    return (
        prompt.replace(USER_NAME_PLACEHOLDER, user_name)
        .replace(TARGET_LANGUAGE_PLACEHOLDER, target_language)
        .replace(NATIVE_LANGUAGE_PLACEHOLDER, native_language)
        .replace(LEVEL_PLACEHOLDER, level)
    )


# Блок до промпту персони: слова зі словника, які співрозмовник тренує в розмові.
VOCAB_TRAINING_PROMPT = (
    "Words to practise. {user_name} is learning these words (word: translation). "
    "Weave some of them naturally into the conversation, a few at a time, never all "
    "at once and never forced. Gently encourage {user_name} to use them too, and "
    "briefly explain a meaning if needed. Keep your usual style and all rules above.\n"
    "{words}"
)


def build_vocab_training_prompt(
    *, user_name: str, words: list[tuple[str, str]]
) -> str | None:
    """Блок зі словами для тренування; words = [(слово, переклад)]. Порожній список = None."""
    if not words:
        return None
    lines = "\n".join(f"- {word}: {translation}" for word, translation in words)
    return VOCAB_TRAINING_PROMPT.format(user_name=user_name, words=lines)


# Інструкція для перекладу слова, яке додаєш у словник.
TRANSLATE_WORD_PROMPT = (
    "You help a language learner build a personal dictionary. "
    "The learner studies language '{word_lang}' (ISO 639-1 code); their native "
    "language is '{translation_lang}'. You get a word and, if available, the sentence "
    "where it appeared. First decide whether the word is a word of '{word_lang}'. "
    "If it is not (for example, it is a word of '{translation_lang}' or of any other "
    "language), set is_word_lang to false and leave lemma and translation empty. "
    "Otherwise return its base dictionary form (lemma) in '{word_lang}' and a short "
    "translation into '{translation_lang}' in the meaning used in that sentence."
)


def build_translation_prompt(
    *, word: str, word_lang: str, translation_lang: str, context: str | None
) -> tuple[str, str]:
    """Системна інструкція і повідомлення з даними для перекладу слова."""
    system = TRANSLATE_WORD_PROMPT.format(
        word_lang=word_lang, translation_lang=translation_lang
    )
    user = f"Word: {word}"
    if context:
        user += f"\nSentence: {context}"
    return system, user
