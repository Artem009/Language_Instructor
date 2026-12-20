from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.companions import service
from app.modules.companions.schemas import CompanionCreate, CompanionRead, CompanionUpdate
from app.modules.sessions.dependencies import get_current_user
from app.modules.users.schemas import UserRead

router = APIRouter(prefix="/companions", tags=["companions"])


def _not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "Companion not found")


def _personality_not_available(exc: service.PersonalityNotAvailable) -> HTTPException:
    """422 з причиною: not_found | not_listed."""
    return HTTPException(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        {
            "message": "Personality is not available",
            "field": "personality_id",
            "code": exc.reason,
        },
    )


def _voice_not_available(exc: service.VoiceNotAvailable) -> HTTPException:
    """422 з причиною: not_found | not_listed | wrong_gender."""
    return HTTPException(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        {
            "message": "Voice is not available for this companion",
            "field": "voice",
            "code": exc.reason,
        },
    )


@router.get("", response_model=list[CompanionRead])
async def list_companions(
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Усі персонажі поточного користувача в порядку створення (активний має is_active)."""
    return await service.get_companions(db, user_id=user.id)


@router.post("", response_model=CompanionRead, status_code=status.HTTP_201_CREATED)
async def create_companion(
    data: CompanionCreate,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Новий персонаж, неактивний."""
    try:
        return await service.create_companion(db, user_id=user.id, data=data)
    except service.VoiceNotAvailable as exc:
        raise _voice_not_available(exc)
    except service.PersonalityNotAvailable as exc:
        raise _personality_not_available(exc)


@router.get("/{companion_id}", response_model=CompanionRead)
async def get_companion(
    companion_id: int,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await service.get_companion(db, user_id=user.id, companion_id=companion_id)
    except service.CompanionNotFound:
        raise _not_found()


@router.patch("/{companion_id}", response_model=CompanionRead)
async def update_companion(
    companion_id: int,
    data: CompanionUpdate,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await service.update_companion(
            db, user_id=user.id, companion_id=companion_id, data=data
        )
    except service.CompanionNotFound:
        raise _not_found()
    except service.VoiceNotAvailable as exc:
        raise _voice_not_available(exc)
    except service.PersonalityNotAvailable as exc:
        raise _personality_not_available(exc)


@router.post("/{companion_id}/activate", response_model=CompanionRead)
async def activate_companion(
    companion_id: int,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Робить персонажа активним: далі в усіх чатах відповідає він."""
    try:
        return await service.activate_companion(
            db, user_id=user.id, companion_id=companion_id
        )
    except service.CompanionNotFound:
        raise _not_found()


@router.delete("/{companion_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_companion(
    companion_id: int,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Видаляє персонажа. Останнього не можна (409); якщо видалено активного,
    активним стає найновіший з решти."""
    try:
        await service.delete_companion(db, user_id=user.id, companion_id=companion_id)
    except service.CompanionNotFound:
        raise _not_found()
    except service.LastCompanion:
        raise HTTPException(status.HTTP_409_CONFLICT, "Cannot delete the last companion")
