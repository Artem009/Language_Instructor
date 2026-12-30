from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.consents import service
from app.modules.consents.schemas import ConsentsAccept, ConsentsRead
from app.modules.sessions.dependencies import get_current_user
from app.modules.users.schemas import UserRead

router = APIRouter(prefix="/consents", tags=["consents"])


def consents_error(exc: service.ConsentsRequired) -> HTTPException:
    """422 для згод: однаково при реєстрації і для наявного користувача."""
    return HTTPException(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        {
            "message": "Current versions of all consents must be accepted",
            "field": "consents",
            "code": "consents_required",
            "kinds": exc.kinds,
        },
    )


@router.get("", response_model=ConsentsRead)
async def get_consents(
    user: UserRead = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    """Чинні версії згод і які з них прийнято. complete = false: треба запит згод."""
    return await service.get_consents(db, user_id=user.id)


@router.post("", response_model=ConsentsRead)
async def accept_consents(
    data: ConsentsAccept,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Прийняти все, чого бракує (акаунти, створені до згод, або нова версія тексту)."""
    try:
        return await service.accept_consents(db, user_id=user.id, accepted=data.consents)
    except service.ConsentsRequired as exc:
        raise consents_error(exc)
