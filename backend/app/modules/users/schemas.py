from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.modules.consents.schemas import ConsentsAccept
from app.modules.users.enums import CefrLevel


class LanguageSettings(BaseModel):
    """Мови й рівень, усі поля необов'язкові. Спільне для реєстрації і зміни профілю.
    Коди мов перевіряє сервіс (є в languages і доступні для ролі)."""

    target_language: str | None = Field(default=None, min_length=2, max_length=8)
    native_language: str | None = Field(default=None, min_length=2, max_length=8)
    level: CefrLevel | None = None

    @field_validator("target_language", "native_language", mode="before")
    @classmethod
    def normalize_lang(cls, v: object) -> object:
        return v.strip().lower() if isinstance(v, str) else v


class UserRegister(LanguageSettings, ConsentsAccept):
    """Реєстрація. Не передані мови й рівень беруться з .env (DEFAULT_*).
    consents обов'язкове: чинні версії всіх згод перевіряє сервіс."""

    name: str = Field(min_length=1, max_length=100)
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name must not be empty")
        return v

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.lower()


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    target_language: str
    native_language: str
    level: CefrLevel


class UserUpdate(LanguageSettings):
    """Зміна профілю: лише передані поля."""


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.lower()


class AccountDelete(BaseModel):
    """Підтвердження видалення акаунта поточним паролем."""

    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str


class RegisterResponse(TokenResponse):
    """Відповідь реєстрації: користувач одразу авторизований."""

    user: UserRead


class UserCredentials(BaseModel):
    """Лише те, що потрібно для перевірки пароля: id і хеш пароля."""

    id: int
    password: str
