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

## Режим розмови (вільні руки)

У чаті перемикач «Режим розмови»: мікрофон слухає сам, розпізнавання мовлення (VAD, модель Silero) працює в браузері й надсилає фразу, коли ви замовкли, відповідь AI грає вголос, після чого мікрофон знову слухає. Потрібні `OPENAI_API_KEY` (розпізнавання), `ANTHROPIC_API_KEY` (відповіді) і `GOOGLE_API_KEY` (озвучення через Gemini TTS; без нього відповідь прийде лише текстом) у `.env`.

Налаштування в кореневому `.env` (фронтенд отримує їх через `GET /voice/config`, перезапустіть бекенд після зміни):

- `VOICE_SILENCE_MS` — скільки мс тиші завершує фразу (1500). Збільште, якщо обриває посеред думки.
- `VOICE_MIN_SPEECH_MS` — коротші звуки вважаються шумом (400).
- `VOICE_VAD_THRESHOLD` — чутливість 0–1 (0.5); більше = менше реагує на шум.

Файли VAD копіюються в `frontend/public/vad/` автоматично перед `npm run dev` і `npm run build`. Мікрофон і утримання екрана працюють лише по HTTPS або на `localhost`.

## Підказка для розпізнавання мовлення

Щоб розпізнавання (OpenAI STT) не плутало схожі мови (напр. українську з російською), у запит додається підказка з таблиці `stt_prompts` за парою мов користувача (`target_language`, `native_language`). Текст пишеться рідною мовою користувача: якими мовами він говорить, з якою схожою мовою їх не плутати, і в кінці коротка фраза мовою навчання (для OpenAI це попередній текст, а не інструкція). Міграція додає пари en+uk, uk+en, en+ru, uk+ru, ru+uk, ru+en (і приховану мову `ru` у `languages`, якщо її ще немає); якщо для пари рядка немає, підказка не надсилається. Нову пару додають вручну:

```sql
INSERT INTO stt_prompts (target_language, native_language, prompt)
VALUES ('<мова навчання>', '<рідна мова>', '<текст підказки рідною мовою>');
```

Зміни в таблиці діють одразу, перезапуск не потрібен.
