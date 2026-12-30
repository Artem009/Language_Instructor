from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.consents.documents import ConsentKind


class ConsentAccept(BaseModel):
    """Одна згода: що прийнято і яку версію користувач бачив на екрані."""

    kind: ConsentKind
    version: str = Field(min_length=1, max_length=16)


class ConsentsAccept(BaseModel):
    consents: list[ConsentAccept] = Field(max_length=20)


class ConsentRecord(BaseModel):
    """Збережена згода."""

    model_config = ConfigDict(from_attributes=True)

    kind: ConsentKind
    version: str
    accepted_at: datetime


class ConsentStatus(BaseModel):
    """Чинна версія і коли її прийнято (null = ще не прийнято)."""

    kind: ConsentKind
    version: str
    accepted_at: datetime | None


class ConsentsRead(BaseModel):
    # true = прийнято чинні версії всього; false = треба показати запит згод
    complete: bool
    consents: list[ConsentStatus]
