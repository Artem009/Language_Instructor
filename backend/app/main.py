from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.database import engine
from app.modules.health.router import router as health_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(title="Language Instructor API", lifespan=lifespan)

# Кожен модуль (app/modules/<name>/) має свій router; підключаємо їх тут.
app.include_router(health_router)
