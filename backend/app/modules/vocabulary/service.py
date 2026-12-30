from datetime import datetime, timezone

from fsrs import Card, Rating, State
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.ai.service import AIKeyNotConfigured, AIRequestFailed, translate_word
from app.modules.plans import service as plans_service
from app.modules.plans.limits import LimitCode, PlanLimitReached
from app.modules.rooms.models import VocabMode
from app.modules.users.repository import UserRepository
from app.modules.vocabulary.models import ReviewRating, Vocabulary, VocabularyState
from app.modules.vocabulary.repository import VocabularyRepository
from app.modules.vocabulary.scheduler import get_scheduler
from app.modules.vocabulary.schemas import (
    VocabularyCard,
    VocabularyCreate,
    VocabularyRead,
    VocabularyUpdate,
)

VOCABULARY_LIMIT_DEFAULT = 50
VOCABULARY_LIMIT_MAX = 200

CARDS_LIMIT_DEFAULT = 20
CARDS_LIMIT_MAX = 100


# Мови, де іменники пишуться з великої літери (німецька, люксембурзька): das Haus.
CAPITALIZED_NOUN_LANGS = {"de", "lb"}


class WordNotFound(Exception):
    """Слова немає в словнику користувача (назовні це 404)."""


class WordAlreadyExists(Exception):
    """Слово (у базовій формі) вже є в словнику (назовні це 409)."""

    def __init__(self, *, word: VocabularyRead) -> None:
        super().__init__("Word already in vocabulary")
        self.word = word


class WordNotInTargetLanguage(Exception):
    """AI визначив, що слово не з мови, яку вивчає користувач: нічого не збережено (назовні 422)."""


class DictionaryLimitReached(PlanLimitReached):
    """У словнику вже стільки слів, скільки дозволяє план: нічого не збережено (назовні 429)."""

    code = LimitCode.DICTIONARY_WORDS


async def _check_dictionary_limit(db: AsyncSession, *, user_id: int) -> None:
    """Слів (усіх мов) уже стільки, скільки дозволяє план -> DictionaryLimitReached.
    NULL у плані = без обмеження."""
    plan = await plans_service.get_user_plan(db, user_id=user_id)
    limit = plan.dictionary_words_limit
    if limit is None:
        return
    count = await VocabularyRepository(db).count(user_id=user_id)
    if count >= limit:
        raise DictionaryLimitReached(limit=limit, used=count, plan=plan.code)


class TranslationFailed(Exception):
    """AI не переклав слово, тому слово не збережене (назовні 503 або 502)."""

    def __init__(self, *, not_configured: bool = False) -> None:
        super().__init__("Translation failed")
        self.not_configured = not_configured


async def _get_own_word(db: AsyncSession, *, user_id: int, word_id: int) -> Vocabulary:
    word = await VocabularyRepository(db).get_by_id(user_id=user_id, word_id=word_id)
    if word is None:
        raise WordNotFound
    return word


def _dictionary_case(*, word: str, word_lang: str) -> str:
    """Регістр слова у словнику: нижній, а в мовах, де іменники пишуться з великої, як є."""
    return word if word_lang in CAPITALIZED_NOUN_LANGS else word.lower()


async def add_word(
    db: AsyncSession,
    *,
    user_id: int,
    word_lang: str,
    translation_lang: str,
    data: VocabularyCreate,
) -> VocabularyRead:
    """Додає слово в базовій формі з AI-перекладом. Без перекладу слово не зберігаємо.

    word_lang: мова, яку користувач вивчає; translation_lang: його рідна мова (з профілю).
    """
    # ========================== ADD WORD ==========================
    repo = VocabularyRepository(db)

    # ===================== CHECK CLICKED WORD IS NOT IN VOCABULARY =====================
    # Щоб не платити за переклад слова, яке вже є.
    clicked = _dictionary_case(word=data.word, word_lang=word_lang)
    existing = await repo.get_by_word(
        user_id=user_id, word=clicked, word_lang=word_lang
    )
    if existing is not None:
        raise WordAlreadyExists(word=VocabularyRead.model_validate(existing))

    # ===================== CHECK DICTIONARY LIMIT (BEFORE PAID TRANSLATION) =====================
    await _check_dictionary_limit(db, user_id=user_id)

    # ===================== TRANSLATE WITH AI =====================
    try:
        result = await translate_word(
            word=clicked,
            word_lang=word_lang,
            translation_lang=translation_lang,
            context=data.context,
        )
    except AIKeyNotConfigured as exc:
        raise TranslationFailed(not_configured=True) from exc
    except AIRequestFailed as exc:
        raise TranslationFailed() from exc

    # ===================== CHECK WORD IS IN TARGET LANGUAGE =====================
    # Напр. натиснули українське слово, а вчать англійську: у словник не додаємо.
    if not result.is_word_lang:
        raise WordNotInTargetLanguage

    # ===================== CHECK BASE FORM IS NOT IN VOCABULARY =====================
    # running -> run: базова форма могла вже бути в словнику.
    lemma = _dictionary_case(word=result.lemma, word_lang=word_lang)
    if lemma != clicked:
        existing = await repo.get_by_word(
            user_id=user_id, word=lemma, word_lang=word_lang
        )
        if existing is not None:
            raise WordAlreadyExists(word=VocabularyRead.model_validate(existing))

    # ===================== LOCK USER AND RECHECK DICTIONARY LIMIT =====================
    # Одночасні додавання того самого користувача йдуть по черзі, тож ліміт не обійти.
    await UserRepository(db).lock(user_id=user_id)
    try:
        await _check_dictionary_limit(db, user_id=user_id)
    except DictionaryLimitReached:
        await db.rollback()
        raise

    # ===================== SAVE WORD =====================
    word = await repo.add(
        user_id=user_id,
        data=data.model_copy(update={"word": lemma}),
        word_lang=word_lang,
        translation_lang=translation_lang,
        translation=result.translation,
    )
    if word is None:
        # Те саме слово щойно додали паралельним запитом.
        await db.rollback()
        existing = await repo.get_by_word(
            user_id=user_id, word=lemma, word_lang=word_lang
        )
        raise WordAlreadyExists(word=VocabularyRead.model_validate(existing))

    # ===================== COMMIT AND RETURN WORD =====================
    await db.commit()
    return VocabularyRead.model_validate(word)


async def count_words(db: AsyncSession, *, user_id: int) -> int:
    """Скільки слів у словнику користувача (усіх мов): саме це обмежує план."""
    return await VocabularyRepository(db).count(user_id=user_id)


async def find_word(
    db: AsyncSession, *, user_id: int, word: str, word_lang: str
) -> VocabularyRead | None:
    """Для попапу: слово зі словника або None, якщо його там немає."""
    found = await VocabularyRepository(db).get_by_word(
        user_id=user_id, word=word.strip(), word_lang=word_lang.strip().lower()
    )
    return VocabularyRead.model_validate(found) if found else None


async def list_words(
    db: AsyncSession,
    *,
    user_id: int,
    word_lang: str,
    is_active: bool | None,
    limit: int,
    offset: int,
) -> list[VocabularyRead]:
    words = await VocabularyRepository(db).get_list(
        user_id=user_id,
        word_lang=word_lang,
        is_active=is_active,
        limit=limit,
        offset=offset,
    )
    return [VocabularyRead.model_validate(w) for w in words]


async def get_cards(
    db: AsyncSession, *, user_id: int, word_lang: str, limit: int
) -> list[VocabularyRead]:
    """Слова, яким настав час повторення, спершу найстаріші."""
    words = await VocabularyRepository(db).get_due(
        user_id=user_id, word_lang=word_lang, limit=limit
    )
    return [VocabularyRead.model_validate(w) for w in words]


async def get_training_words(
    db: AsyncSession, *, user_id: int, mode: VocabMode, word_lang: str
) -> list[VocabularyRead]:
    """Слова, які персонаж тренує в кімнаті: auto = найслабші, manual = активні, off = жодних.
    Лише слова мови word_lang (мова, яку користувач зараз вивчає).

    Скільки слів: VOCAB_TRAINING_WORDS у .env.
    """
    # ========================== GET TRAINING WORDS ==========================
    repo = VocabularyRepository(db)
    limit = settings.vocab_training_words

    # ===================== PICK WORDS BY ROOM MODE =====================
    if mode == VocabMode.AUTO:
        words = await repo.get_weakest(user_id=user_id, word_lang=word_lang, limit=limit)
    elif mode == VocabMode.MANUAL:
        words = await repo.get_active(user_id=user_id, word_lang=word_lang, limit=limit)
    else:
        words = []

    # ===================== RETURN WORDS =====================
    return [VocabularyRead.model_validate(w) for w in words]


async def update_word(
    db: AsyncSession, *, user_id: int, word_id: int, data: VocabularyUpdate
) -> VocabularyRead:
    # ========================== UPDATE WORD ==========================

    # ===================== GET OWN WORD =====================
    word = await _get_own_word(db, user_id=user_id, word_id=word_id)

    # ===================== UPDATE FIELDS =====================
    word = await VocabularyRepository(db).update(word=word, data=data)

    # ===================== COMMIT AND RETURN WORD =====================
    await db.commit()
    return VocabularyRead.model_validate(word)


async def delete_word(db: AsyncSession, *, user_id: int, word_id: int) -> None:
    # ========================== DELETE WORD ==========================

    # ===================== DELETE OWN WORD =====================
    if not await VocabularyRepository(db).delete(user_id=user_id, word_id=word_id):
        raise WordNotFound

    # ===================== COMMIT =====================
    await db.commit()


async def review_word(
    db: AsyncSession, *, user_id: int, word_id: int, rating: ReviewRating
) -> VocabularyRead:
    """Відповідь у картці: FSRS рахує новий стан слова і дату наступного повторення."""
    # ========================== REVIEW WORD ==========================

    # ===================== FIND WORD =====================
    word = await _get_own_word(db, user_id=user_id, word_id=word_id)

    # ===================== BUILD FSRS CARD =====================
    # У нового слова step = NULL, а fsrs чекає 0 (перший крок навчання).
    step = word.step
    if step is None and word.state != VocabularyState.REVIEW:
        step = 0
    card = Card(
        card_id=word.id,
        state=State(word.state),
        step=step,
        stability=word.stability,
        difficulty=word.difficulty,
        due=word.due,
        last_review=word.last_review,
    )

    # ===================== REVIEW =====================
    reviewed_at = datetime.now(timezone.utc)
    card, _ = get_scheduler().review_card(card, Rating(rating), reviewed_at)

    # ===================== SAVE STATE =====================
    # Забув вивчене слово: Review -> Relearning.
    is_lapse = (
        word.state == VocabularyState.REVIEW and card.state == State.Relearning
    )
    repo = VocabularyRepository(db)
    word = await repo.update_review_state(
        word=word,
        card=VocabularyCard(
            state=VocabularyState(card.state.value),
            step=card.step,
            stability=card.stability,
            difficulty=card.difficulty,
            due=card.due,
            last_review=card.last_review,
        ),
        is_lapse=is_lapse,
    )

    # ===================== LOG REVIEW =====================
    # Журнал для статистики й підлаштування ваг FSRS; та сама транзакція.
    await repo.add_review(word_id=word.id, rating=rating, reviewed_at=reviewed_at)

    # ===================== COMMIT AND RETURN WORD =====================
    await db.commit()
    return VocabularyRead.model_validate(word)
