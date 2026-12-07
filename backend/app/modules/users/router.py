from fastapi import APIRouter, Depends, HTTPException, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.redis import get_redis
from app.modules.sessions import service as sessions_service
from app.modules.sessions.dependencies import get_current_session, get_current_user
from app.modules.sessions.schemas import CurrentSession
from app.modules.users import service
from app.modules.users.schemas import RegisterResponse, TokenResponse, UserLogin, UserRead, UserRegister

router = APIRouter(prefix="/users", tags=["users"])


@router.post(
    "/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED
)
async def register(
    data: UserRegister,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    """Реєстрація з автоматичним входом: у відповіді користувач і access_token."""
    try:
        user, token = await service.register_user(db, redis=redis, data=data)
    except service.EmailAlreadyRegistered:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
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
