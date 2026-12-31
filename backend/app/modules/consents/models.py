from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.modules.consents.documents import ConsentKind

# 'adult', 'terms', ... для CHECK: список видів береться з ConsentKind
_KINDS_SQL = ", ".join(f"'{kind.value}'" for kind in ConsentKind)


class Consent(Base):
    """Доказ згоди: хто, що, яку версію і коли прийняв. Рядки лише додаються:
    нова версія документа = новий рядок, старий лишається як історія."""

    __tablename__ = "consents"
    __table_args__ = (
        # Повторне прийняття тієї самої версії не змінює першу дату.
        # Цей же індекс обслуговує пошук за user_id.
        UniqueConstraint("user_id", "kind", "version", name="uq_consents_user_kind_version"),
        CheckConstraint(f"kind IN ({_KINDS_SQL})", name="ck_consents_kind"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    # Що прийнято (ConsentKind)
    kind: Mapped[str] = mapped_column(String(32))
    # Версія документа або формулювання (documents.CURRENT_VERSIONS)
    version: Mapped[str] = mapped_column(String(16))
    # Час сервера, а не клієнта
    accepted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
