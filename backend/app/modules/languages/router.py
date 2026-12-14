from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.languages import service
from app.modules.languages.schemas import LanguageRead
from app.modules.sessions.dependencies import get_current_session

router = APIRouter(prefix="/languages", tags=["languages"])


@router.get(
    "",
    response_model=list[LanguageRead],
    dependencies=[Depends(get_current_session)],
)
async def list_languages(db: AsyncSession = Depends(get_db)):
    """Мови для вибору в профілі (лише ті, що доступні хоча б в одній ролі).
    Приховані мови (обидва прапорці false) сюди не потрапляють."""
    return await service.get_public_languages(db)
