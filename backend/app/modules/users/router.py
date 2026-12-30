from fastapi import APIRouter, Depends, HTTPException, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.redis import get_redis
from app.modules.consents.router import consents_error
from app.modules.consents.service import ConsentsRequired
from app.modules.sessions import service as sessions_service
from app.modules.sessions.dependencies import get_current_session, get_current_user
from app.modules.sessions.schemas import CurrentSession
from app.modules.users import service
from app.modules.users.schemas import (
    AccountDelete,
    RegisterResponse,
    TokenResponse,
    UserLogin,
    UserRead,
    UserRegister,
    UserUpdate,
)

router = APIRouter(prefix="/users", tags=["users"])


def _language_error(
    exc: service.LanguageNotAvailable | service.SameTargetAndNative,
) -> HTTPException:
    """422 для мов: однаково при реєстрації і зміні профілю."""
    if isinstance(exc, service.LanguageNotAvailable):
        return HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            {"message": "Language is not available", "field": exc.field, "code": exc.code},
        )
    return HTTPException(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "Target and native languages must differ",
    )


@router.post(
    "/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED
)
async def register(
    data: UserRegister,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    """Реєстрація з автоматичним входом: у відповіді користувач і access_token.
    Мови й рівень необов'язкові: без них діють значення з .env.
    Без чинних версій усіх згод (consents) акаунт не створюється: 422."""
    try:
        user, token = await service.register_user(db, redis=redis, data=data)
    except ConsentsRequired as exc:
        raise consents_error(exc)
    except service.EmailAlreadyRegistered:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    except (service.LanguageNotAvailable, service.SameTargetAndNative) as exc:
        raise _language_error(exc)
    return RegisterResponse(user=user, access_token=token)


@router.post("/login", response_model=TokenResponse)
async def login(
    data: UserLogin,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    try:
        token = await service.login_user(db, redis=redis, data=data)
    except service.InvalidCredentials:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserRead)
async def get_me(user: UserRead = Depends(get_current_user)):
    return user


@router.patch("/me", response_model=UserRead)
async def update_me(
    data: UserUpdate,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    """Зміна мови, яку вивчаєш, рідної мови і рівня (лише передані поля)."""
    try:
        return await service.update_profile(db, redis=redis, user=user, data=data)
    except (service.LanguageNotAvailable, service.SameTargetAndNative) as exc:
        raise _language_error(exc)


@router.post("/me/delete", status_code=status.HTTP_204_NO_CONTENT)
async def delete_me(
    data: AccountDelete,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> None:
    """Назавжди видаляє акаунт з усіма даними. Невірний пароль: 403
    (не 401, бо сесія дійсна і фронтенд не має виходити з акаунта)."""
    try:
        await service.delete_account(db, redis=redis, user=user, password=data.password)
    except service.WrongPassword:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Wrong password")


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    current_session: CurrentSession = Depends(get_current_session),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> None:
    """Завершує лише поточну сесію (ту, чий токен у запиті)."""
    await sessions_service.delete_session(
        db, redis=redis, session_id=current_session.session_id
    )
