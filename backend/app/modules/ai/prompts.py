import re
from functools import lru_cache
from pathlib import Path

from app.core.config import settings

# Тексти персон лежать поруч: app/modules/ai/personas/<назва>.md
PERSONAS_DIR = Path(__file__).resolve().parent / "personas"

_PERSONA_NAME = re.compile(r"^[a-z0-9_-]+$")


# Плейсхолдер у тексті персони, замість якого підставляється ім'я користувача з профілю.
USER_NAME_PLACEHOLDER = "{user_name}"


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


def build_system_prompt(*, user_name: str) -> str | None:
    """Системний промпт для конкретного користувача: {user_name} у персоні -> ім'я з профілю."""
    prompt = get_system_prompt()
    return prompt.replace(USER_NAME_PLACEHOLDER, user_name) if prompt else None
