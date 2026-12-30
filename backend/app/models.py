"""Реєстр усіх моделей: імпорт цього файлу гарантує, що всі таблиці
є в Base.metadata (потрібно для зовнішніх ключів і для Alembic).
Новий модуль з моделями додаємо сюди."""
from app.modules.companions.models import Companion  # noqa: F401
from app.modules.consents.models import Consent  # noqa: F401
from app.modules.hands_free.models import HandsFreeSession  # noqa: F401
from app.modules.languages.models import Language  # noqa: F401
from app.modules.messages.models import Message  # noqa: F401
from app.modules.personalities.models import Personality  # noqa: F401
from app.modules.plans.models import Plan  # noqa: F401
from app.modules.room_members.models import RoomMember  # noqa: F401
from app.modules.rooms.models import Room  # noqa: F401
from app.modules.sessions.models import Session  # noqa: F401
from app.modules.stt_prompts.models import SttPrompt  # noqa: F401
from app.modules.tts_voices.models import TtsVoice  # noqa: F401
from app.modules.usage.models import DailyUsage  # noqa: F401
from app.modules.users.models import User  # noqa: F401
from app.modules.vocabulary.models import Vocabulary, VocabularyReview  # noqa: F401
