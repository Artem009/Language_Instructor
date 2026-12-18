from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.sessions.dependencies import get_current_user
from app.modules.users.schemas import UserRead
from app.modules.vocabulary import service
from app.modules.vocabulary.schemas import (
    VocabularyCreate,
    VocabularyRead,
    VocabularyReview,
    VocabularyUpdate,
)
from app.modules.vocabulary.service import (
    CARDS_LIMIT_DEFAULT,
    CARDS_LIMIT_MAX,
    VOCABULARY_LIMIT_DEFAULT,
    VOCABULARY_LIMIT_MAX,
)

# Особистий словник поточного користувача: чужих слів не видно (404).
router = APIRouter(prefix="/vocabulary", tags=["vocabulary"])


def _word_not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "Word not found")


@router.post("", response_model=VocabularyRead, status_code=status.HTTP_201_CREATED)
async def add_word(
    data: VocabularyCreate,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Додає слово в базовій формі з AI-перекладом.

    409: слово вже є (у detail.word саме слово). 422: слово не з мови, яку
    користувач вивчає. 429: у словнику вже стільки слів, скільки дозволяє план
    (перевіряється до AI-перекладу; видалене слово звільняє місце).
    503: AI не налаштований, 502: AI не відповів.
    У разі 422/429/502/503 слово не збережене.
    """
    try:
        return await service.add_word(
            db,
            user_id=user.id,
            word_lang=user.target_language,
            translation_lang=user.native_language,
            data=data,
        )
    except service.WordAlreadyExists as exc:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            {
                "message": "Word already in vocabulary",
                "word": exc.word.model_dump(mode="json"),
            },
        )
    except service.DictionaryLimitReached as exc:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            {"message": "Dictionary word limit reached", "limit": exc.limit},
        )
    except service.WordNotInTargetLanguage:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            {"message": "Word is not in the target language", "code": "not_target_language"},
        )
    except service.TranslationFailed as exc:
        if exc.not_configured:
            raise HTTPException(
                status.HTTP_503_SERVICE_UNAVAILABLE, "AI is not configured"
            )
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Translation failed")


@router.get("/lookup", response_model=VocabularyRead | None)
async def lookup_word(
    word: str = Query(min_length=1, max_length=100),
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Для попапу: слово мовою, яку користувач вивчає, зі словника або null, якщо його там немає."""
    return await service.find_word(
        db, user_id=user.id, word=word, word_lang=user.target_language
    )


@router.get("/cards", response_model=list[VocabularyRead])
async def get_cards(
    limit: int = Query(CARDS_LIMIT_DEFAULT, ge=1, le=CARDS_LIMIT_MAX),
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Картки: слова мови, яку користувач вивчає, яким настав час повторення (due <= зараз)."""
    return await service.get_cards(
        db, user_id=user.id, word_lang=user.target_language, limit=limit
    )


@router.get("", response_model=list[VocabularyRead])
async def list_words(
    is_active: bool | None = None,
    limit: int = Query(VOCABULARY_LIMIT_DEFAULT, ge=1, le=VOCABULARY_LIMIT_MAX),
    offset: int = Query(0, ge=0),
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Слова словника мовою, яку користувач зараз вивчає, нові спершу.
    Слова інших мов (після зміни мови в профілі) приховані, але не видалені."""
    return await service.list_words(
        db,
        user_id=user.id,
        word_lang=user.target_language,
        is_active=is_active,
        limit=limit,
        offset=offset,
    )


@router.post("/{word_id}/review", response_model=VocabularyRead)
async def review_word(
    word_id: int,
    data: VocabularyReview,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Відповідь у картці (rating 1–4). Повертає слово з новою датою повторення."""
    try:
        return await service.review_word(
            db, user_id=user.id, word_id=word_id, rating=data.rating
        )
    except service.WordNotFound:
        raise _word_not_found()


@router.patch("/{word_id}", response_model=VocabularyRead)
async def update_word(
    word_id: int,
    data: VocabularyUpdate,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Галочка «активне» і/або виправлений переклад."""
    try:
        return await service.update_word(db, user_id=user.id, word_id=word_id, data=data)
    except service.WordNotFound:
        raise _word_not_found()


@router.delete("/{word_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_word(
    word_id: int,
    user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    try:
        await service.delete_word(db, user_id=user.id, word_id=word_id)
    except service.WordNotFound:
        raise _word_not_found()
