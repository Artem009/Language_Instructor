from enum import StrEnum


class CefrLevel(StrEnum):
    """Рівень володіння цільовою мовою за шкалою CEFR.
    Окремий файл без залежностей: його імпортують і модель, і core/config.py."""

    A1 = "A1"
    A2 = "A2"
    B1 = "B1"
    B2 = "B2"
    C1 = "C1"
    C2 = "C2"
