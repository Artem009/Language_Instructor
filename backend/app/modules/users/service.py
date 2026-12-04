from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.modules.users.models import User
from app.modules.users.schemas import UserRegister


class EmailAlreadyRegistered(Exception):
    pass


async def register_user(db: AsyncSession, data: UserRegister) -> User:
    user = User(
        name=data.name,
        email=data.email,
        password=hash_password(data.password),
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError as exc:  # унікальний індекс на email
        await db.rollback()
        raise EmailAlreadyRegistered from exc
    await db.refresh(user)
    return user
