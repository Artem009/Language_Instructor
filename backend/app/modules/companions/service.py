from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.companions.models import Companion, CompanionGender
from app.modules.companions.repository import CompanionRepository
from app.modules.companions.schemas import CompanionCreate, CompanionRead, CompanionUpdate
from app.modules.personalities.service import get_default_personality, get_personality
from app.modules.tts_voices.service import get_voice
from app.modules.users.repository import UserRepository

# Ім'я персонажа, якщо його не вказали при створенні: за статтю.
DEFAULT_COMPANION_NAMES = {
    CompanionGender.FEMALE: "Mariana",
    CompanionGender.MALE: "Adrian",
}

# Голос персонажа, якщо його не вказали: за статтю (tts_voices.code).
DEFAULT_VOICES = {
    CompanionGender.FEMALE: "Leda",
    CompanionGender.MALE: "Achird",
}

# Перший персонаж кожного користувача (створюється при реєстрації і міграцією для наявних)
DEFAULT_COMPANION_GENDER = CompanionGender.FEMALE
DEFAULT_COMPANION_NAME = DEFAULT_COMPANION_NAMES[DEFAULT_COMPANION_GENDER]


class CompanionNotFound(Exception):
    """Персонажа немає або він чужий (назовні це 404)."""


class VoiceNotAvailable(Exception):
    """Голосу немає в каталозі, він прихований (і не поточний) або іншої статі (назовні 422)."""

    def __init__(self, *, voice: str, reason: str) -> None:
        super().__init__(f"voice {voice!r}: {reason}")
        self.voice = voice
        self.reason = reason  # not_found | not_listed | wrong_gender


class PersonalityNotAvailable(Exception):
    """Характеру немає або він прихований і не поточний для персонажа (назовні 422)."""

    def __init__(self, *, personality_id: int, reason: str) -> None:
        super().__init__(f"personality {personality_id}: {reason}")
        self.personality_id = personality_id
        self.reason = reason  # not_found | not_listed


class LastCompanion(Exception):
    """Останнього персонажа видалити не можна: хтось має відповідати в чатах (назовні 409)."""


async def create_default_companion(db: AsyncSession, *, user_id: int) -> CompanionRead:
    """Створює користувачу активного персонажа за замовчуванням (Mariana, характер friend).
    Без commit: викликається в транзакції реєстрації."""
    # ========================== CREATE DEFAULT COMPANION ==========================

    # ===================== FIND DEFAULT PERSONALITY =====================
    personality = await get_default_personality(db)

    # ===================== SAVE ACTIVE COMPANION =====================
    return await CompanionRepository(db).add(
        companion=Companion(
            user_id=user_id,
            name=DEFAULT_COMPANION_NAME,
            gender=DEFAULT_COMPANION_GENDER.value,
            voice=DEFAULT_VOICES[DEFAULT_COMPANION_GENDER],
            personality_id=personality.id,
            is_active=True,
        )
    )


async def _check_voice(
    db: AsyncSession,
    *,
    voice: str,
    gender: CompanionGender,
    current_voice: str | None = None,
) -> None:
    """Голос має бути в каталозі й тієї самої статі, що й персонаж. Прихований
    (is_listed = false) дозволений лише якщо він уже стоїть у персонажа."""
    found = await get_voice(db, code=voice)
    if found is None:
        raise VoiceNotAvailable(voice=voice, reason="not_found")
    if not found.is_listed and voice != current_voice:
        raise VoiceNotAvailable(voice=voice, reason="not_listed")
    if found.gender != gender:
        raise VoiceNotAvailable(voice=voice, reason="wrong_gender")


async def _check_personality(
    db: AsyncSession, *, personality_id: int, current_id: int | None = None
) -> None:
    """Характер має існувати і бути видимим; прихований дозволений лише якщо він
    уже стоїть у персонажа."""
    found = await get_personality(db, personality_id=personality_id)
    if found is None:
        raise PersonalityNotAvailable(personality_id=personality_id, reason="not_found")
    if not found.is_listed and personality_id != current_id:
        raise PersonalityNotAvailable(personality_id=personality_id, reason="not_listed")


async def get_active_companion(db: AsyncSession, *, user_id: int) -> CompanionRead | None:
    """Активний персонаж користувача або None, якщо його немає."""
    return await CompanionRepository(db).get_active(user_id=user_id)


async def get_active_speech(
    db: AsyncSession, *, user_id: int
) -> tuple[str | None, str | None]:
    """Голос і інтонація активного персонажа для озвучення: (voice, style).
    Інтонація = своя персонажа або default_intonation його характеру.
    Немає персонажа -> (None, None): тоді озвучення бере TTS_VOICE / TTS_INSTRUCTIONS."""
    # ========================== GET ACTIVE SPEECH ==========================

    # ===================== LOAD ACTIVE COMPANION =====================
    companion = await get_active_companion(db, user_id=user_id)
    if companion is None:
        return None, None

    # ===================== OWN INTONATION OR PERSONALITY DEFAULT =====================
    if companion.intonation:
        return companion.voice, companion.intonation
    personality = await get_personality(db, personality_id=companion.personality_id)
    return companion.voice, personality.default_intonation if personality else None


async def get_companions(db: AsyncSession, *, user_id: int) -> list[CompanionRead]:
    """Усі персонажі користувача в порядку створення."""
    return await CompanionRepository(db).get_all(user_id=user_id)


async def get_companion(
    db: AsyncSession, *, user_id: int, companion_id: int
) -> CompanionRead:
    """Персонаж користувача; немає або чужий -> CompanionNotFound."""
    companion = await CompanionRepository(db).get(user_id=user_id, companion_id=companion_id)
    if companion is None:
        raise CompanionNotFound
    return companion


async def create_companion(
    db: AsyncSession, *, user_id: int, data: CompanionCreate
) -> CompanionRead:
    """Створює нового персонажа. Він неактивний: активним його робить activate_companion.
    Без імені отримує ім'я за замовчуванням для своєї статі."""
    # ========================== CREATE COMPANION ==========================

    # ===================== RESOLVE NAME (DEFAULT BY GENDER) =====================
    name = data.name or DEFAULT_COMPANION_NAMES[data.gender]

    # ===================== RESOLVE AND CHECK VOICE =====================
    # Без голосу: голос за замовчуванням для статі; вказаний: лише видимий і своєї статі.
    voice = data.voice or DEFAULT_VOICES[data.gender]
    await _check_voice(db, voice=voice, gender=data.gender)

    # ===================== RESOLVE AND CHECK PERSONALITY =====================
    if data.personality_id is None:
        personality_id = (await get_default_personality(db)).id
    else:
        personality_id = data.personality_id
        await _check_personality(db, personality_id=personality_id)

    # ===================== SAVE INACTIVE COMPANION =====================
    companion = await CompanionRepository(db).add(
        companion=Companion(
            user_id=user_id,
            name=name,
            gender=data.gender.value,
            voice=voice,
            personality_id=personality_id,
            intonation=data.intonation,
            is_active=False,
        )
    )

    # ===================== COMMIT AND RETURN =====================
    await db.commit()
    return companion


async def update_companion(
    db: AsyncSession, *, user_id: int, companion_id: int, data: CompanionUpdate
) -> CompanionRead:
    """Змінює передані поля персонажа."""
    # ========================== UPDATE COMPANION ==========================

    # ===================== FIND OWN COMPANION =====================
    companion = await get_companion(db, user_id=user_id, companion_id=companion_id)

    # ===================== COLLECT CHANGED FIELDS =====================
    changes = {
        field: value
        for field, value in data.model_dump(
            mode="json", exclude_unset=True, exclude_none=True
        ).items()
        if value != getattr(companion, field)
    }
    # Інтонацію можна скинути (null або ""), тож None тут теж зміна.
    if "intonation" in data.model_fields_set and data.intonation != companion.intonation:
        changes["intonation"] = data.intonation

    # ===================== RESOLVE VOICE FOR NEW GENDER =====================
    gender = CompanionGender(changes.get("gender", companion.gender))
    if "gender" in changes and data.voice is None:
        # Стать змінили без голосу: поточний голос лишається, якщо він тієї самої
        # статі, інакше голос за замовчуванням для нової статі.
        current = await get_voice(db, code=companion.voice)
        if current is None or current.gender != gender:
            changes["voice"] = DEFAULT_VOICES[gender]

    # ===================== CHECK VOICE MATCHES GENDER =====================
    if "voice" in changes or "gender" in changes:
        # Голос, переданий явно (навіть такий самий, як зараз), має пасувати новій статі.
        await _check_voice(
            db,
            voice=changes.get("voice", data.voice or companion.voice),
            gender=gender,
            current_voice=companion.voice,
        )

    # ===================== CHECK PERSONALITY =====================
    if "personality_id" in changes:
        await _check_personality(
            db,
            personality_id=changes["personality_id"],
            current_id=companion.personality_id,
        )

    if not changes:
        return companion

    # ===================== SAVE CHANGES =====================
    await CompanionRepository(db).update(companion_id=companion_id, changes=changes)
    await db.commit()

    # ===================== RETURN UPDATED COMPANION =====================
    return companion.model_copy(update=changes)


async def activate_companion(
    db: AsyncSession, *, user_id: int, companion_id: int
) -> CompanionRead:
    """Робить персонажа активним (він відповідає в усіх чатах); попередній стає неактивним."""
    # ========================== ACTIVATE COMPANION ==========================
    repo = CompanionRepository(db)

    # ===================== LOCK USER =====================
    # Одночасні активації/видалення того самого користувача йдуть по черзі.
    await UserRepository(db).lock(user_id=user_id)

    # ===================== FIND OWN COMPANION =====================
    companion = await get_companion(db, user_id=user_id, companion_id=companion_id)
    if companion.is_active:
        await db.rollback()
        return companion

    # ===================== SWITCH ACTIVE COMPANION =====================
    await repo.deactivate_all(user_id=user_id)
    await repo.set_active(companion_id=companion_id)
    await db.commit()

    # ===================== RETURN ACTIVE COMPANION =====================
    return companion.model_copy(update={"is_active": True})


async def delete_companion(db: AsyncSession, *, user_id: int, companion_id: int) -> None:
    """Видаляє персонажа. Останнього видалити не можна (LastCompanion). Якщо видаляється
    активний, активним стає найновіший з тих, що лишилися."""
    # ========================== DELETE COMPANION ==========================
    repo = CompanionRepository(db)

    # ===================== LOCK USER =====================
    # Інакше два одночасні видалення могли б лишити користувача без персонажів.
    await UserRepository(db).lock(user_id=user_id)

    # ===================== FIND OWN COMPANION =====================
    companion = await get_companion(db, user_id=user_id, companion_id=companion_id)

    # ===================== CHECK IT IS NOT THE LAST ONE =====================
    if await repo.count(user_id=user_id) <= 1:
        await db.rollback()
        raise LastCompanion

    # ===================== DELETE COMPANION =====================
    await repo.delete(companion_id=companion_id)

    # ===================== ACTIVATE ANOTHER IF ACTIVE WAS DELETED =====================
    if companion.is_active:
        newest = await repo.get_newest(user_id=user_id)
        await repo.set_active(companion_id=newest.id)

    # ===================== COMMIT =====================
    await db.commit()
