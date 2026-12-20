from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.companions.models import Companion, CompanionGender
from app.modules.companions.repository import CompanionRepository
from app.modules.companions.schemas import CompanionCreate, CompanionRead, CompanionUpdate
from app.modules.users.repository import UserRepository

# Ім'я персонажа, якщо його не вказали при створенні: за статтю.
DEFAULT_COMPANION_NAMES = {
    CompanionGender.FEMALE: "Elsa",
    CompanionGender.MALE: "Leo",
}

# Перший персонаж кожного користувача (створюється при реєстрації і міграцією для наявних)
DEFAULT_COMPANION_GENDER = CompanionGender.FEMALE
DEFAULT_COMPANION_NAME = DEFAULT_COMPANION_NAMES[DEFAULT_COMPANION_GENDER]


class CompanionNotFound(Exception):
    """Персонажа немає або він чужий (назовні це 404)."""


class LastCompanion(Exception):
    """Останнього персонажа видалити не можна: хтось має відповідати в чатах (назовні 409)."""


async def create_default_companion(db: AsyncSession, *, user_id: int) -> CompanionRead:
    """Створює користувачу активного персонажа за замовчуванням (Ельза). Без commit:
    викликається в транзакції реєстрації."""
    return await CompanionRepository(db).add(
        companion=Companion(
            user_id=user_id,
            name=DEFAULT_COMPANION_NAME,
            gender=DEFAULT_COMPANION_GENDER.value,
            is_active=True,
        )
    )


async def get_active_companion(db: AsyncSession, *, user_id: int) -> CompanionRead | None:
    """Активний персонаж користувача або None, якщо його немає."""
    return await CompanionRepository(db).get_active(user_id=user_id)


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

    # ===================== SAVE INACTIVE COMPANION =====================
    companion = await CompanionRepository(db).add(
        companion=Companion(
            user_id=user_id,
            name=name,
            gender=data.gender.value,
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
