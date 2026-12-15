from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.stt_prompts.repository import SttPromptRepository


async def get_stt_prompt(
    db: AsyncSession, *, target_language: str, native_language: str
) -> str | None:
    """Текст підказки STT для пари мов користувача (коди ISO 639-1).
    None, якщо для пари немає рядка або текст порожній: тоді підказка не надсилається."""
    # ========================== GET STT PROMPT ==========================

    # ===================== FIND PROMPT BY LANGUAGE PAIR =====================
    row = await SttPromptRepository(db).get(
        target_language=target_language, native_language=native_language
    )
    if row is None:
        return None

    # ===================== SKIP EMPTY TEXT =====================
    prompt = row.prompt.strip()
    return prompt or None
