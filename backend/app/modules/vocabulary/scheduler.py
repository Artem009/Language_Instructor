from datetime import timedelta
from functools import lru_cache

from fsrs import Scheduler

from app.core.config import settings


@lru_cache
def get_scheduler() -> Scheduler:
    """Спільний планувальник FSRS з налаштувань FSRS_* у .env (стандартні ваги).

    Без стану й без бази, тож один екземпляр ділять усі запити.
    Створюється один раз: після зміни .env треба перезапустити бекенд.
    """
    return Scheduler(
        desired_retention=settings.fsrs_desired_retention,
        learning_steps=tuple(
            timedelta(minutes=m) for m in settings.fsrs_learning_steps
        ),
        relearning_steps=tuple(
            timedelta(minutes=m) for m in settings.fsrs_relearning_steps
        ),
        maximum_interval=settings.fsrs_maximum_interval,
    )
