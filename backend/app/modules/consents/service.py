from collections.abc import Collection

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.consents.documents import CURRENT_VERSIONS, ConsentKind
from app.modules.consents.repository import ConsentRepository
from app.modules.consents.schemas import ConsentAccept, ConsentsRead, ConsentStatus


class ConsentsRequired(Exception):
    """Не прийнято чинні версії (згоди немає або версія застаріла)."""

    def __init__(self, *, kinds: list[ConsentKind]) -> None:
        super().__init__(f"consents required: {', '.join(kinds)}")
        self.kinds = kinds


def validate_consents(
    *, accepted: list[ConsentAccept], required: Collection[ConsentKind]
) -> None:
    """Кидає ConsentsRequired, якщо серед accepted немає чинної версії хоча б одного
    з required. Стара версія (напр. вкладка відкрита до оновлення тексту) не
    рахується: користувач нового тексту не бачив."""
    current = {c.kind for c in accepted if c.version == CURRENT_VERSIONS[c.kind]}
    missing = [kind for kind in ConsentKind if kind in required and kind not in current]
    if missing:
        raise ConsentsRequired(kinds=missing)


async def get_consents(db: AsyncSession, *, user_id: int) -> ConsentsRead:
    """Чинні версії і які з них користувач уже прийняв."""
    # ========================== GET CONSENTS ==========================

    # ===================== LOAD ACCEPTED CONSENTS =====================
    records = await ConsentRepository(db).get_all(user_id=user_id)
    accepted_at = {(r.kind, r.version): r.accepted_at for r in records}

    # ===================== COMPARE WITH CURRENT VERSIONS =====================
    consents = [
        ConsentStatus(
            kind=kind,
            version=CURRENT_VERSIONS[kind],
            accepted_at=accepted_at.get((kind, CURRENT_VERSIONS[kind])),
        )
        for kind in ConsentKind
    ]
    return ConsentsRead(
        complete=all(c.accepted_at is not None for c in consents), consents=consents
    )


async def accept_consents(
    db: AsyncSession, *, user_id: int, accepted: list[ConsentAccept]
) -> ConsentsRead:
    """Для користувача, який уже має акаунт: приймає все, чого йому бракує.
    Бракує хоча б чогось -> ConsentsRequired, нічого не зберігається."""
    # ========================== ACCEPT CONSENTS ==========================

    # ===================== FIND PENDING CONSENTS =====================
    status = await get_consents(db, user_id=user_id)
    pending = [c.kind for c in status.consents if c.accepted_at is None]

    # ===================== VALIDATE ACCEPTED VERSIONS =====================
    validate_consents(accepted=accepted, required=pending)

    # ===================== SAVE CONSENTS =====================
    await ConsentRepository(db).add_current(user_id=user_id, kinds=pending)
    await db.commit()

    # ===================== RETURN UPDATED STATUS =====================
    return await get_consents(db, user_id=user_id)
