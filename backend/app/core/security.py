import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.config import settings

JWT_ALGORITHM = "HS256"

# Argon2id з рекомендованими параметрами бібліотеки (сіль генерується автоматично).
_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


# Фіктивний хеш, щоб перевірка для неіснуючого email тривала стільки ж,
# скільки для існуючого (не видаємо, які email зареєстровані).
DUMMY_PASSWORD_HASH = _hasher.hash("dummy-password-for-timing")


def create_access_token(session_id: str) -> str:
    """JWT, у якому лише id сесії. Термін дії контролюється через sessions.expires_at у БД."""
    return jwt.encode({"sid": session_id}, settings.jwt_secret, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> str | None:
    """Повертає id сесії з токена або None, якщо підпис невалідний."""
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[JWT_ALGORITHM])
    except jwt.InvalidTokenError:
        return None
    sid = payload.get("sid")
    return sid if isinstance(sid, str) else None
