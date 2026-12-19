from sqlalchemy import CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.modules.users.enums import CefrLevel

# 'A1', 'A2', ... для CHECK: список рівнів береться з CefrLevel
_LEVELS_SQL = ", ".join(f"'{level.value}'" for level in CefrLevel)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(f"level IN ({_LEVELS_SQL})", name="ck_users_level"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    # Тут зберігається лише хеш пароля, ніколи не сам пароль.
    password: Mapped[str] = mapped_column(String(255))
    # Мова, яку користувач вивчає (код з таблиці languages)
    target_language: Mapped[str] = mapped_column(
        String(8), ForeignKey("languages.code")
    )
    # Рідна мова, яку користувач розуміє (код з таблиці languages)
    native_language: Mapped[str] = mapped_column(
        String(8), ForeignKey("languages.code")
    )
    # Рівень цільової мови (CefrLevel)
    level: Mapped[str] = mapped_column(String(2))
    # Тарифний план (таблиця plans). План, у якому є користувачі, видалити не можна.
    plan_id: Mapped[int] = mapped_column(Integer, ForeignKey("plans.id"))
