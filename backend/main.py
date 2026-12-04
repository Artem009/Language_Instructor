from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.responses import PlainTextResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from db import engine, get_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(title="Language Instructor API", lifespan=lifespan)


@app.get("/health", response_class=PlainTextResponse)
def health() -> str:
    return "OK"


@app.get("/health/db", response_class=PlainTextResponse)
async def health_db(db: AsyncSession = Depends(get_db)) -> str:
    await db.execute(text("SELECT 1"))
    return "OK"
