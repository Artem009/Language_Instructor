from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.modules.users.enums import CefrLevel


class UserRegister(BaseModel):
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


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.lower()


class TokenResponse(BaseModel):
    access_token: str


class RegisterResponse(TokenResponse):
    """Відповідь реєстрації: користувач одразу авторизований."""

    user: UserRead


class UserCredentials(BaseModel):
    """Лише те, що потрібно для перевірки пароля: id і хеш пароля."""

    id: int
    password: str
