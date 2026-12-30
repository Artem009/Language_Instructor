from redis.asyncio import Redis
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    hash_password,
    verify_password,
)
from app.modules.room_members.repository import RoomMemberRepository
from app.modules.rooms.repository import RoomRepository
from app.modules.sessions.redis_repository import SessionRedisRepository
from app.modules.sessions.repository import SessionRepository
from app.modules.sessions.schemas import SessionCacheData
from app.modules.sessions.service import create_session
from app.modules.users.models import User
from app.modules.users.redis_repository import UserRedisRepository
from app.modules.users.repository import UserRepository
from app.modules.companions.service import create_default_companion
from app.modules.consents.documents import ConsentKind
from app.modules.consents.repository import ConsentRepository
from app.modules.consents.service import validate_consents
from app.modules.languages import service as languages_service
from app.modules.plans.repository import PlanRepository
from app.modules.users.schemas import UserLogin, UserRead, UserRegister, UserUpdate


class EmailAlreadyRegistered(Exception):
    pass


class InvalidCredentials(Exception):
    pass


class WrongPassword(Exception):
    """Пароль для підтвердження дії не збігається з паролем акаунта."""


class LanguageNotAvailable(Exception):
    """Мови немає в таблиці languages або її не можна обрати в цій ролі."""

    def __init__(self, *, field: str, code: str) -> None:
        super().__init__(f"{field}: language {code!r} is not available")
        self.field = field
        self.code = code


class DefaultPlanNotFound(Exception):
    """Плану з DEFAULT_PLAN немає в таблиці plans (помилка налаштування сервера)."""


class SameTargetAndNative(Exception):
    """Мова, яку вивчаєш, збігається з рідною."""


async def validate_languages(
    db: AsyncSession,
    *,
    chosen_target: str | None,
    chosen_native: str | None,
    fallback_target: str,
    fallback_native: str,
) -> None:
    """Спільне для реєстрації і профілю: перевіряє мови, які обрав користувач (chosen_*).
    fallback_* діють, якщо мову не обрано (поточні в профілі, з .env при реєстрації);
    їх за таблицею не перевіряємо, вони можуть бути прихованими."""
    # ========================== VALIDATE LANGUAGES ==========================

    # ===================== VALIDATE TARGET LANGUAGE =====================
    if chosen_target is not None:
        language = await languages_service.get_language(db, code=chosen_target)
        if language is None or not language.can_target:
            raise LanguageNotAvailable(field="target_language", code=chosen_target)

    # ===================== VALIDATE NATIVE LANGUAGE =====================
    if chosen_native is not None:
        language = await languages_service.get_language(db, code=chosen_native)
        if language is None or not language.can_native:
            raise LanguageNotAvailable(field="native_language", code=chosen_native)

    # ===================== CHECK TARGET DIFFERS FROM NATIVE =====================
    if (chosen_target or fallback_target) == (chosen_native or fallback_native):
        raise SameTargetAndNative


async def register_user(
    db: AsyncSession, *, redis: Redis, data: UserRegister
) -> tuple[UserRead, str]:
    """Створює користувача і одразу відкриває для нього сесію.
    Повертає користувача без пароля і JWT, як після логіну."""
    # ========================== REGISTER ==========================

    # ===================== VALIDATE CONSENTS =====================
    # Без 18+, умов, політики й згоди на AI акаунт не створюємо.
    validate_consents(accepted=data.consents, required=list(ConsentKind))

    # ===================== VALIDATE LANGUAGES =====================
    # Не передані мови й рівень беруться з .env; користувач змінить їх у профілі.
    await validate_languages(
        db,
        chosen_target=data.target_language,
        chosen_native=data.native_language,
        fallback_target=settings.default_target_language,
        fallback_native=settings.default_native_language,
    )

    # ===================== FIND DEFAULT PLAN =====================
    # Код плану з .env (DEFAULT_PLAN), ліміти плану в таблиці plans.
    plan = await PlanRepository(db).get_by_code(code=settings.default_plan)
    if plan is None:
        raise DefaultPlanNotFound(settings.default_plan)

    # ===================== SAVE USER WITH HASHED PASSWORD, LANGUAGES AND PLAN =====================
    try:
        user = await UserRepository(db).add(
            user=User(
                name=data.name,
                email=data.email,
                password=hash_password(data.password),
                target_language=data.target_language or settings.default_target_language,
                native_language=data.native_language or settings.default_native_language,
                level=data.level or settings.default_level,
                plan_id=plan.id,
            )
        )

        # ===================== CREATE DEFAULT COMPANION (ELSA) =====================
        # У тій самій транзакції: користувача без активного персонажа не буває.
        await create_default_companion(db, user_id=user.id)

        # ===================== SAVE CONSENTS =====================
        # Теж у тій самій транзакції: акаунта без доказу згод не буде.
        await ConsentRepository(db).add_current(user_id=user.id, kinds=list(ConsentKind))
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        # 23505 = порушення унікальності (email). Інше (напр. мови з .env немає
        # в таблиці languages) не ховаємо під "email зайнятий".
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise EmailAlreadyRegistered from exc
        raise

    # ===================== START SESSION (AUTO LOGIN) =====================
    user_read = UserRead.model_validate(user)
    token = await start_session(db, redis=redis, user=user_read)

    # ===================== RETURN USER AND JWT =====================
    return user_read, token


async def login_user(db: AsyncSession, *, redis: Redis, data: UserLogin) -> str:
    """Перевіряє email і пароль, створює сесію (Postgres + кеш у Redis),
    повертає JWT з її id."""
    # ========================== LOGIN ==========================

    # ===================== FIND PASSWORD BY EMAIL =====================
    credentials = await UserRepository(db).get_password_by_email(email=data.email)

    # ===================== VERIFY PASSWORD =====================
    # Хеш перевіряємо завжди, навіть якщо користувача немає: однаковий час відповіді.
    password_ok = verify_password(
        data.password, credentials.password if credentials else DUMMY_PASSWORD_HASH
    )
    if credentials is None or not password_ok:
        raise InvalidCredentials

    # ===================== GET USER WITHOUT PASSWORD =====================
    user = await UserRepository(db).get_by_id(user_id=credentials.id)

    # ===================== START SESSION AND RETURN JWT =====================
    return await start_session(db, redis=redis, user=user)


async def start_session(db: AsyncSession, *, redis: Redis, user: UserRead) -> str:
    """Спільне для логіну і реєстрації: створює сесію (Postgres + кеш у Redis),
    повертає JWT з її id."""
    # ========================== START SESSION ==========================

    # ===================== CREATE SESSION =====================
    session = await create_session(db, user_id=user.id)

    # ===================== CACHE SESSION IN REDIS =====================
    await SessionRedisRepository(redis).set(
        session_id=session.id,
        data=SessionCacheData(user_id=user.id),
        expires_at=session.expires_at,
    )

    # ===================== CACHE USER IN REDIS (REFRESH TTL) =====================
    await UserRedisRepository(redis).set(user=user, expires_at=session.expires_at)

    # ===================== RETURN JWT WITH SESSION ID =====================
    return create_access_token(str(session.id))


async def get_user(db: AsyncSession, *, user_id: int) -> UserRead | None:
    """Користувач без пароля або None, якщо такого немає."""
    return await UserRepository(db).get_by_id(user_id=user_id)


async def update_profile(
    db: AsyncSession, *, redis: Redis, user: UserRead, data: UserUpdate
) -> UserRead:
    """Змінює мови й рівень користувача. Нову мову перевіряємо за таблицею languages
    (існує і дозволена для ролі); поточне значення приймаємо завжди, навіть якщо мова
    прихована (напр. задана вручну в БД)."""
    # ========================== UPDATE PROFILE ==========================

    # ===================== COLLECT CHANGED FIELDS =====================
    changes = {
        field: value
        for field, value in data.model_dump(exclude_unset=True, exclude_none=True).items()
        if value != getattr(user, field)
    }
    if not changes:
        return user

    # ===================== VALIDATE LANGUAGES =====================
    await validate_languages(
        db,
        chosen_target=changes.get("target_language"),
        chosen_native=changes.get("native_language"),
        fallback_target=user.target_language,
        fallback_native=user.native_language,
    )

    # ===================== SAVE CHANGES =====================
    await UserRepository(db).update(user_id=user.id, changes=changes)
    await db.commit()

    # ===================== DROP USER CACHE =====================
    # Наступний запит перечитає користувача з Postgres і закешує нову версію.
    await UserRedisRepository(redis).delete(user_id=user.id)

    # ===================== RETURN UPDATED USER =====================
    return user.model_copy(update=changes)


async def delete_account(
    db: AsyncSession, *, redis: Redis, user: UserRead, password: str
) -> None:
    """Назавжди видаляє акаунт і всі дані користувача: чати з повідомленнями, словник,
    персонажів, статистику, сесії на всіх пристроях. Одна транзакція: або все, або нічого.
    Невірний пароль -> WrongPassword, нічого не змінюється."""
    # ========================== DELETE ACCOUNT ==========================

    # ===================== VERIFY PASSWORD =====================
    credentials = await UserRepository(db).get_password_by_email(email=user.email)
    if credentials is None or not verify_password(password, credentials.password):
        raise WrongPassword

    # ===================== LOCK USER =====================
    # Поки видаляємо, паралельний запит не створить нову сесію чи кімнату користувача.
    await UserRepository(db).lock(user_id=user.id)

    # ===================== REMEMBER SESSIONS (FOR REDIS) =====================
    session_ids = await SessionRepository(db).get_ids_by_user_id(user_id=user.id)

    # ===================== DELETE ROOMS WITH MESSAGES =====================
    # Кімнати не належать користувачу напряму, каскад від users їх не зачепить.
    # Кімнату, де є ще хтось, лишаємо: зникнуть тільки повідомлення цього користувача.
    room_ids = await RoomMemberRepository(db).get_sole_room_ids(user_id=user.id)
    await RoomRepository(db).delete_many(room_ids=room_ids)

    # ===================== DELETE USER (DB CASCADES THE REST) =====================
    await UserRepository(db).delete(user_id=user.id)
    await db.commit()

    # ===================== DROP SESSIONS AND USER FROM REDIS =====================
    # Без цього інші пристрої лишалися б авторизованими з кешу.
    await SessionRedisRepository(redis).delete_many(session_ids=session_ids)
    await UserRedisRepository(redis).delete(user_id=user.id)
