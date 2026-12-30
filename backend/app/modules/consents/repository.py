from collections.abc import Collection

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.consents.documents import CURRENT_VERSIONS, ConsentKind
from app.modules.consents.models import Consent
from app.modules.consents.schemas import ConsentRecord


class ConsentRepository:
    """Доступ до таблиці consents. Транзакціями (commit/rollback) керує сервіс."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def add_current(self, *, user_id: int, kinds: Collection[ConsentKind]) -> None:
        """Записує прийняття чинних версій (без commit). Уже прийнята версія
        лишається з першою датою, тож одночасні запити безпечні."""
        if not kinds:
            return
        await self.db.execute(
            insert(Consent)
            .values(
                [
                    {
                        "user_id": user_id,
                        "kind": kind.value,
                        "version": CURRENT_VERSIONS[kind],
                    }
                    for kind in kinds
                ]
            )
            .on_conflict_do_nothing(constraint="uq_consents_user_kind_version")
        )

    async def get_all(self, *, user_id: int) -> list[ConsentRecord]:
        """Усі згоди користувача, разом зі старими версіями."""
        result = await self.db.scalars(select(Consent).where(Consent.user_id == user_id))
        return [ConsentRecord.model_validate(c) for c in result.all()]
