from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import app.models  # noqa: F401  (реєструє всі моделі)
from app.core.config import settings
from app.core.database import engine
from app.core.redis import redis_client
from app.modules.consents.router import router as consents_router
from app.modules.hands_free.router import router as hands_free_router
from app.modules.health.router import router as health_router
from app.modules.languages.router import router as languages_router
from app.modules.messages.router import router as messages_router
from app.modules.plans.limits import PlanLimitReached, plan_limit_handler
from app.modules.plans.router import router as plans_router
from app.modules.rooms.router import router as rooms_router
from app.modules.usage.router import router as usage_router
from app.modules.users.router import router as users_router
from app.modules.vocabulary.router import router as vocabulary_router
from app.modules.companions.router import router as companions_router
from app.modules.tts_voices.router import router as tts_voices_router
from app.modules.personalities.router import router as personalities_router
from app.modules.voice.router import config_router as voice_config_router
from app.modules.voice.router import router as voice_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()
    await redis_client.aclose()


app = FastAPI(title="Language Instructor API", lifespan=lifespan)

# Дозволяємо фронтенду (Vite dev-сервер) звертатися до API з браузера.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Будь-який вичерпаний ліміт плану -> 429 з однаковим описом (app/modules/plans/limits.py).
app.add_exception_handler(PlanLimitReached, plan_limit_handler)

# Кожен модуль (app/modules/<name>/) має свій router; підключаємо їх тут.
app.include_router(health_router)
app.include_router(users_router)
app.include_router(consents_router)
app.include_router(usage_router)
app.include_router(plans_router)
app.include_router(languages_router)
app.include_router(rooms_router)
app.include_router(messages_router)
app.include_router(voice_router)
app.include_router(voice_config_router)
app.include_router(hands_free_router)
app.include_router(vocabulary_router)
app.include_router(companions_router)
app.include_router(tts_voices_router)
app.include_router(personalities_router)
