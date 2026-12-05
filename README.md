# Language Instructor

Застосунок для вивчення мов.

## Backend (FastAPI)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload # http://localhost:8000/health -> OK
```

Модульна структура (за зразком Nest.js):

```
backend/app/
  main.py              # створює FastAPI і підключає router-и модулів
  core/
    config.py          # налаштування з кореневого .env
    database.py        # SQLAlchemy 2 (async + asyncpg), get_db
    redis.py           # клієнт Redis (redis.asyncio), get_redis
  modules/
    health/router.py   # /health і /health/db
    users/             # POST /users/register, POST /users/login (JWT лише з session id), GET /users/me, POST /users/logout; таблиця users: id, name, email, password (хеш argon2)
    <name>/            # новий модуль: router.py, service.py, models.py, schemas.py
```

URL бази береться з `DATABASE_URL`.

Міграції (Alembic, з папки `backend`):

```bash
alembic upgrade head                                  # застосувати всі міграції
alembic revision --autogenerate -m "опис змін"        # нова міграція після зміни моделей
alembic downgrade -1                                  # відкотити останню
```

Нову модель треба додати в `backend/app/models.py` (реєстр усіх моделей), щоб її бачили Alembic і зовнішні ключі. Перевірити зв'язок з базою: `http://localhost:8000/health/db` -> OK.

## Локальна база даних (Docker)

Потрібен Docker з Docker Compose.

```bash
cp .env.example .env                          # один раз; за потреби змініть паролі
docker compose up -d                          # база для розробки на localhost:5432
docker compose --profile test up -d db_test   # тестова база на localhost:5433
docker compose up -d redis                    # Redis на localhost:6379 (також стартує з docker compose up -d)
```

- Дані основної бази зберігаються у volume `db_data`; тестова база тримає дані в пам'яті й чиста після кожного перезапуску.
- Рядки підключення: `DATABASE_URL` і `TEST_DATABASE_URL` у `.env`.
- Зупинити: `docker compose --profile test down`. Зупинити й видалити дані: `docker compose --profile test down -v`.
