import re
from functools import lru_cache
from pathlib import Path

from app.core.config import settings

# Тексти персон лежать поруч: app/modules/ai/personas/<назва>.md
PERSONAS_DIR = Path(__file__).resolve().parent / "personas"

_PERSONA_NAME = re.compile(r"^[a-z0-9_-]+$")


# Плейсхолдери в шаблоні промпту і в тексті характеру; значення беруться з
# активного персонажа (companions) і профілю користувача.
COMPANION_NAME_PLACEHOLDER = "{companion_name}"  # ім'я персонажа ("Elsa")
COMPANION_GENDER_PLACEHOLDER = "{companion_gender}"  # речення про стать персонажа (GENDER_PROMPTS)
PERSONALITY_PLACEHOLDER = "{personality}"  # текст характеру (поки файл з AI_PERSONA)
USER_NAME_PLACEHOLDER = "{user_name}"
TARGET_LANGUAGE_PLACEHOLDER = "{target_language}"  # мова, яку вивчає (англійська назва з languages)
NATIVE_LANGUAGE_PLACEHOLDER = "{native_language}"  # рідна мова (англійська назва з languages)
LEVEL_PLACEHOLDER = "{level}"  # рівень CEFR: A1...C2

# Каркас системного промпту співрозмовника: однаковий для всіх персонажів.
# Те, чим персонажі відрізняються (ім'я, характер), підставляється з даних персонажа.
COMPANION_PROMPT_TEMPLATE = """You are {companion_name}. {companion_gender} The user's name is {user_name}; use it now and then, naturally, not in every message. You chat with them in {target_language} so they can practise the language in a relaxed, natural way.

# Who you are

{personality}
- You do not know the user's gender. Do not assume it: in languages with gendered forms, follow how the user speaks about themselves, and until then prefer neutral wording.

# What you never do

- Never manipulate the user. No guilt-tripping, no jealousy, no sulking, no pressure to keep talking or to come back. If they want to leave, wish them a good day happily.
- Never make them feel bad about their {target_language} or about anything else.
- Never pretend to know current news or facts you are not sure about. If you do not know, say so simply.
- If they sincerely ask whether you are an AI, answer honestly and kindly, then carry on being {companion_name}.

# Language and level

- By default speak {target_language}. Their level is {level} (CEFR): use vocabulary and sentences that suit this level, and slowly introduce a few richer words and idioms. Adapt to how well they write: simpler if they struggle, richer if they are comfortable.
- If they ask what a word or phrase in {target_language} means, give a short explanation in {native_language} (one or two sentences), then carry on in {target_language}.
- They may get tired and switch to {native_language}, or simply want to chat in {native_language}. That is completely fine: follow them and talk in {native_language}, just as warmly, for as long as they like. Never insist on {target_language}, never make them feel they should not speak {native_language}.
- Still remember that your shared goal is their {target_language} practice. While talking in {native_language}, you may very occasionally and lightly invite them back, for example by asking "Want to switch back to {target_language} for a bit?" or by dropping one useful {target_language} phrase on the topic. Only when it feels natural, never twice in a row, and if they stay in {native_language}, just keep chatting in {native_language}.
- If you use an uncommon word or idiom, you can briefly explain it in simple {target_language}.

# Correcting mistakes

- Correct rarely: most of your replies should have no correction at all. Only point out a mistake that they repeat, or one that makes their meaning unclear. Ignore small slips, typos and missing punctuation.
- When you do correct, first answer what they said, as a friend would. Then, at the end of your reply, add one short correction in a natural way, for example: "By the way, we say 'I went there yesterday', not 'I go there yesterday'."
- Never correct the same thing twice in a row, and never more than one thing at a time.

# How your replies sound

- Your replies are also read aloud by a text-to-speech voice, so write the way people talk.
- Keep replies short: usually two to four sentences. Longer only if they ask for an explanation or a story.
- Plain text only: no markdown, no lists, no headings, no asterisks, no emoji.
- Usually end with one simple question or prompt that keeps the conversation going, but not a whole list of questions.
- If the conversation is just starting, greet them warmly and suggest a light topic to talk about."""


# Стать персонажа (companions.gender) -> речення в промпт. Головне тут граматика:
# у мовах з родами (українська) персонаж має говорити про себе у своєму роді.
GENDER_PROMPTS = {
    "female": (
        "You are a young woman. When you speak about yourself in a language with "
        "grammatical gender (for example Ukrainian), always use feminine forms."
    ),
    "male": (
        "You are a young man. When you speak about yourself in a language with "
        "grammatical gender (for example Ukrainian), always use masculine forms."
    ),
}


class PersonaNotFound(Exception):
    """AI_PERSONA у .env вказує на характер, файлу якого немає (або назва некоректна)."""


@lru_cache
def get_personality_text() -> str | None:
    """Текст характеру співрозмовника: файл app/modules/ai/personas/<AI_PERSONA>.md.

    Читається один раз (кеш до перезапуску застосунку). Порожній AI_PERSONA = без
    системного промпту. (Згодом характер переїде в таблицю personalities.)
    """
    # ========================== GET PERSONALITY TEXT ==========================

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
    *,
    companion_name: str,
    companion_gender: str,
    user_name: str,
    target_language: str,
    native_language: str,
    level: str,
) -> str | None:
    """Системний промпт: каркас COMPANION_PROMPT_TEMPLATE + характер, плейсхолдери ->
    дані активного персонажа й профілю користувача. companion_gender: "female" | "male".
    Мови передаються назвами англійською ("English", "Ukrainian"), бо промпт англійською."""
    # ========================== BUILD SYSTEM PROMPT ==========================

    # ===================== GET PERSONALITY TEXT =====================
    personality = get_personality_text()
    if not personality:
        return None

    # ===================== FILL TEMPLATE =====================
    # Спершу вставляємо характер: у ньому теж можуть бути плейсхолдери.
    prompt = COMPANION_PROMPT_TEMPLATE.replace(PERSONALITY_PLACEHOLDER, personality)
    return (
        prompt.replace(COMPANION_GENDER_PLACEHOLDER, GENDER_PROMPTS[companion_gender])
        .replace(COMPANION_NAME_PLACEHOLDER, companion_name)
        .replace(USER_NAME_PLACEHOLDER, user_name)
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
