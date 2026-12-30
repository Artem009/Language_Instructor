"""Що саме має прийняти користувач і яка версія зараз чинна.

Версії terms і privacy збігаються з рядком «Версія ...» у текстах
frontend/src/features/legal/terms.md і privacy.md, adult і ai_processing: це версії
формулювань відповідних галочок. Змінюємо текст по суті -> піднімаємо версію тут
і у фронтенді: усі користувачі побачать запит прийняти нову версію."""
from enum import StrEnum


class ConsentKind(StrEnum):
    # «Мені виповнилося 18 років» (заява користувача, документів не перевіряємо)
    ADULT = "adult"
    # Умови користування
    TERMS = "terms"
    # Політика конфіденційності
    PRIVACY = "privacy"
    # Обробка повідомлень і голосу AI-сервісами Anthropic, OpenAI та Google
    AI_PROCESSING = "ai_processing"


# Для кожного виду має бути рівно одна чинна версія
CURRENT_VERSIONS: dict[ConsentKind, str] = {
    ConsentKind.ADULT: "1.0",
    ConsentKind.TERMS: "1.0",
    ConsentKind.PRIVACY: "1.0",
    ConsentKind.AI_PROCESSING: "1.0",
}
