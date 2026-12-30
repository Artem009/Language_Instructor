from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.vocabulary.models import ReviewRating, Vocabulary, VocabularyReview
from app.modules.vocabulary.schemas import (
    VocabularyCard,
    VocabularyCreate,
    VocabularyUpdate,
)


class VocabularyRepository:
    """Доступ до таблиці vocabulary. Транзакціями (commit/rollback) керує сервіс.
    Усі методи працюють лише зі словами переданого користувача."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def count(self, *, user_id: int) -> int:
        """Скільки слів у словнику користувача (усіх мов)."""
        return await self.db.scalar(
            select(func.count()).select_from(Vocabulary).where(Vocabulary.user_id == user_id)
        )

    async def add(
        self,
        *,
        user_id: int,
        data: VocabularyCreate,
        word_lang: str,
        translation_lang: str,
        translation: str,
    ) -> Vocabulary | None:
        """Додає слово (без commit). Повертає None, якщо таке слово цієї мови
        вже є в словнику користувача (повтор не дає помилки)."""
        return await self.db.scalar(
            insert(Vocabulary)
            .values(
                user_id=user_id,
                word_lang=word_lang,
                translation_lang=translation_lang,
                translation=translation,
                **data.model_dump(),
            )
            .on_conflict_do_nothing(constraint="uq_vocabulary_user_id_word_word_lang")
            .returning(Vocabulary)
        )

    async def get_by_id(self, *, user_id: int, word_id: int) -> Vocabulary | None:
        return await self.db.scalar(
            select(Vocabulary).where(
                Vocabulary.id == word_id, Vocabulary.user_id == user_id
            )
        )

    async def get_by_word(
        self, *, user_id: int, word: str, word_lang: str
    ) -> Vocabulary | None:
        """Чи є це слово в словнику, з великої літери чи з малої (Haus = haus)."""
        lower = word.lower()
        return await self.db.scalar(
            select(Vocabulary).where(
                Vocabulary.user_id == user_id,
                Vocabulary.word.in_({word, lower, lower.capitalize()}),
                Vocabulary.word_lang == word_lang,
            )
        )

    async def get_list(
        self,
        *,
        user_id: int,
        word_lang: str,
        is_active: bool | None,
        limit: int,
        offset: int,
    ) -> list[Vocabulary]:
        """Сторінка словника однієї мови, від нових слів до старих. is_active None = без фільтра."""
        query = select(Vocabulary).where(
            Vocabulary.user_id == user_id, Vocabulary.word_lang == word_lang
        )
        if is_active is not None:
            query = query.where(Vocabulary.is_active == is_active)
        result = await self.db.scalars(
            query.order_by(Vocabulary.created_at.desc(), Vocabulary.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result)

    async def update(self, *, word: Vocabulary, data: VocabularyUpdate) -> Vocabulary:
        """Змінює лише передані поля (is_active, translation) і робить flush.
        null ігноруємо: обидві колонки NOT NULL."""
        changes = data.model_dump(exclude_unset=True, exclude_none=True)
        for field, value in changes.items():
            setattr(word, field, value)
        await self.db.flush()
        return word

    async def update_review_state(
        self, *, word: Vocabulary, card: VocabularyCard, is_lapse: bool
    ) -> Vocabulary:
        """Записує новий стан FSRS після відповіді в картках і робить flush.
        is_lapse: слово забули (Review -> Relearning)."""
        for field, value in card.model_dump().items():
            setattr(word, field, value)
        word.reps += 1
        if is_lapse:
            word.lapses += 1
        await self.db.flush()
        return word

    async def add_review(
        self, *, word_id: int, rating: ReviewRating, reviewed_at: datetime
    ) -> None:
        """Пише відповідь у журнал vocabulary_reviews і робить flush (без commit).
        reviewed_at = той самий час, яким FSRS порахував відповідь."""
        self.db.add(
            VocabularyReview(word_id=word_id, rating=int(rating), reviewed_at=reviewed_at)
        )
        await self.db.flush()

    async def get_due(
        self, *, user_id: int, word_lang: str, limit: int
    ) -> list[Vocabulary]:
        """Слова, яким настав час повторення (due <= зараз), спершу найстаріші."""
        result = await self.db.scalars(
            select(Vocabulary)
            .where(
                Vocabulary.user_id == user_id,
                Vocabulary.word_lang == word_lang,
                Vocabulary.due <= func.now(),
            )
            .order_by(Vocabulary.due.asc(), Vocabulary.id.asc())
            .limit(limit)
        )
        return list(result)

    async def get_weakest(
        self, *, user_id: int, word_lang: str, limit: int
    ) -> list[Vocabulary]:
        """Найслабші слова (для персонажа в режимі auto).

        Порядок: спершу ще жодного разу не повторені (stability NULL), далі
        за стабільністю FSRS від меншої до більшої (S = за скільки днів пам'ять
        падає до 90%), при рівності частіше забуті (lapses), потім ті, кому
        раніше повторювати (due).
        """
        result = await self.db.scalars(
            select(Vocabulary)
            .where(Vocabulary.user_id == user_id, Vocabulary.word_lang == word_lang)
            .order_by(
                Vocabulary.stability.asc().nulls_first(),
                Vocabulary.lapses.desc(),
                Vocabulary.due.asc(),
                Vocabulary.id.asc(),
            )
            .limit(limit)
        )
        return list(result)

    async def get_active(
        self, *, user_id: int, word_lang: str, limit: int
    ) -> list[Vocabulary]:
        """Активні слова, які персонаж вплітає в розмову (для режиму manual)."""
        result = await self.db.scalars(
            select(Vocabulary)
            .where(
                Vocabulary.user_id == user_id,
                Vocabulary.word_lang == word_lang,
                Vocabulary.is_active.is_(True),
            )
            .order_by(Vocabulary.created_at.asc(), Vocabulary.id.asc())
            .limit(limit)
        )
        return list(result)

    async def delete(self, *, user_id: int, word_id: int) -> bool:
        """Видаляє слово (без commit). False, якщо слова немає."""
        result = await self.db.execute(
            delete(Vocabulary).where(
                Vocabulary.id == word_id, Vocabulary.user_id == user_id
            )
        )
        return result.rowcount > 0
