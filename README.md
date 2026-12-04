# Language Instructor

Застосунок для вивчення мов.

## Backend (FastAPI)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload     # http://localhost:8000/health -> OK
```

## Локальна база даних (Docker)

Потрібен Docker з Docker Compose.

```bash
cp .env.example .env                          # один раз; за потреби змініть паролі
docker compose up -d                          # база для розробки на localhost:5432
docker compose --profile test up -d db_test   # тестова база на localhost:5433
```

- Дані основної бази зберігаються у volume `db_data`; тестова база тримає дані в пам'яті й чиста після кожного перезапуску.
- Рядки підключення: `DATABASE_URL` і `TEST_DATABASE_URL` у `.env`.
- Зупинити: `docker compose --profile test down`. Зупинити й видалити дані: `docker compose --profile test down -v`.
