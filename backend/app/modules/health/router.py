from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db

router = APIRouter(prefix="/health", tags=["health"])


@router.get("", response_class=PlainTextResponse)
def health() -> str:
    return "OK"


@router.get("/db", response_class=PlainTextResponse)
async def health_db(db: AsyncSession = Depends(get_db)) -> str:
    await db.execute(text("SELECT 1"))
    return "OK"
