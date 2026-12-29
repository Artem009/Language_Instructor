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

Щоб розпізнавання (OpenAI STT) не плутало схожі мови (напр. українську з російською), у запит додається підказка з таблиці `stt_prompts` за парою мов користувача (`target_language`, `native_language`). Текст пишеться рідною мовою користувача: якими мовами він говорить і з якою схожою мовою їх не плутати. Міграції додають пари en+uk, uk+en, en+ru, uk+ru, ru+uk, ru+en (і приховану мову `ru` у `languages`, якщо її ще немає), а також німецьку, іспанську, французьку, італійську й польську в парі з українською в обидва боки; якщо для пари рядка немає, підказка не надсилається. Нову пару додають вручну:

```sql
INSERT INTO stt_prompts (target_language, native_language, prompt)
VALUES ('<мова навчання>', '<рідна мова>', '<текст підказки рідною мовою>');
```

Зміни в таблиці діють одразу, перезапуск не потрібен.

## Тарифи й ліміти

Плани лежать у таблиці `plans` (`code`: `free`, `pro`), у кожного три ліміти; `NULL` = без обмеження. Зміни в таблиці діють одразу, без перезапуску й деплою.

| Ліміт | Колонка | Free | Pro |
|---|---|---|---|
| Слів у словнику одночасно (усі мови) | `dictionary_words_limit` | 25 | без обмеження |
| Повідомлень на день | `daily_messages_limit` | 30 | 300 |
| Хвилин режиму розмови на день | `daily_voice_minutes_limit` | 10 | 60 |

Що рахується:

- **Повідомлення:** текстові (`POST /rooms/{id}/messages`) і голосові з кнопки мікрофона (`POST /rooms/{id}/voice` без `hands_free_session_id`). Лічильник за день у таблиці `daily_usage`. Репліки режиму розмови й повтор відповіді не рахуються.
- **Режим розмови:** лише час сесій (`hands_free_sessions`, `POST /hands-free/start` і `/stop`), не тривалість аудіо. Сесія, яку не закрили, закінчується на останній репліці.
- **Словник:** скільки слів зараз у словнику; видалене слово звільняє місце.

Денні ліміти оновлюються о 00:00 UTC. Новий користувач отримує план з `.env` `DEFAULT_PLAN` (за замовчуванням `free`). Pro у застосунку поки показується розмитим, перевести користувача можна вручну:

```sql
-- змінити ліміт плану
UPDATE plans SET daily_messages_limit = 50 WHERE code = 'free';
-- перевести користувача на Pro
UPDATE users SET plan_id = (SELECT id FROM plans WHERE code = 'pro') WHERE email = '<email>';
```

На ліміті API відповідає **429**:

```json
{"detail": {"code": "daily_messages", "message": "Daily message limit reached",
            "limit": 30, "used": 30, "unit": "messages", "plan": "free",
            "resets_at": "2026-12-19T00:00:00Z"}}
```

`code`: `daily_messages` (одиниця `messages`), `daily_hands_free` (`seconds`), `dictionary_words` (`words`, `resets_at` = `null`).

API (усе з авторизацією):

- `GET /plans` — усі плани з лімітами.
- `GET /users/me/usage` — план користувача й використання за сьогодні: `messages {used, limit}`, `hands_free {used_seconds, limit_seconds}`, `dictionary {used, limit}`, `resets_at`.
- `GET /users/me/stats?from=YYYY-MM-DD&to=YYYY-MM-DD&tz=Europe/Kyiv` — по днях: репліки користувача, відповіді Ельзи, секунди режиму розмови, плюс підсумки. Дні рахуються в поясі `tz` (за замовчуванням `UTC`), за замовчуванням останні 30 днів, не більше 366.

Фронтенд: сторінка **«Тарифи»** (`/plans`) з використанням і лімітами, **«Статистика»** (`/stats`) з періодом, підсумками й графіками по днях (десктоп і телефон); у чаті залишок повідомлень під полем вводу й таймер дня в панелі режиму розмови.

Деплой: `pip install -r requirements.txt` (пакет `tzdata` потрібен для часових поясів статистики), `alembic upgrade head`, перезапустити бекенд, зібрати фронтенд.

## Персонажі співрозмовника

Хто відповідає в чатах, налаштовує сам користувач. У нього може бути багато персонажів, але активний завжди рівно один (частковий унікальний індекс у `companions`). Активний персонаж відповідає в усіх чатах і озвучує відповіді. Новий користувач отримує Elsa (жінка, голос Leda, характер «Друг»), а міграція дала Elsa всім наявним користувачам.

У персонажа (таблиця `companions`) є:

- `name` — ім'я, яким персонаж себе називає. Дозволені лише літери будь-якої абетки, між словами пробіл, дефіс або апостроф, до 50 символів. Якщо не вказати, ім'я ставиться за статтю: Elsa або Leo.
- `gender` — `female` | `male`. Від статі залежить граматика, якою персонаж говорить про себе (напр. українською), і вибір голосу.
- `voice` — голос Gemini TTS з каталогу `tts_voices` (30 голосів зі статтю й стилем). Обрати можна лише голос своєї статі, а за замовчуванням ставиться Leda або Achird.
- `personality_id` — характер з таблиці `personalities`.
- `intonation` — інтонація озвучення англійською (тон, темп, емоція). `NULL` означає інтонацію за замовчуванням з характеру (`default_intonation`).

Системний промпт складається з каркаса в коді (`COMPANION_PROMPT_TEMPLATE` у `backend/app/modules/ai/prompts.py`: правила мови, виправлень і стилю відповідей) і даних персонажа: ім'я, речення про стать, текст характеру (`personalities.prompt`) і дані профілю користувача. Текст характеру пишеться англійською, нейтрально щодо статі, без імені: їх підставляє шаблон. У ньому можна вживати плейсхолдери `{user_name}`, `{target_language}`, `{native_language}` і `{level}`.

**Приховані значення.** У `tts_voices` і `personalities` є прапорець `is_listed`. Якщо він `false`, голос або характер не показується в переліку для вибору, але персонаж, у якого це значення вже стоїть, працює з ним. API при зміні персонажа приймає видиме значення або те, що вже стоїть у цього персонажа, тож редагування імені чи голосу прихований характер не скидає. Інтерфейс показує його як обраний з позначкою «особистий». Прихований характер додають і призначають SQL-запитом:

```sql
INSERT INTO personalities (code, name, description, prompt, default_intonation, is_listed)
VALUES ('<code>', '<назва>', '<опис для інтерфейсу>', '- <риси характеру англійською>', '<інтонація англійською>', false);
UPDATE companions SET personality_id = (SELECT id FROM personalities WHERE code = '<code>') WHERE id = <id персонажа>;
```

Зміни в таблицях діють з наступної відповіді, перезапуск не потрібен.

API (усе з авторизацією):

- `GET /companions` — персонажі користувача. `POST /companions` створює неактивного персонажа з полями `name`, `gender`, `voice`, `personality_id` та `intonation` (усі необов'язкові). `GET` і `PATCH /companions/{id}` показують і змінюють персонажа: `intonation: null` скидає інтонацію до характеру, а якщо змінити стать без голосу, голос стане стандартним для нової статі.
- `POST /companions/{id}/activate` — зробити активним. `DELETE /companions/{id}` — видалити. Останнього персонажа видалити не можна (409), а якщо видалити активного, активним стане найновіший з решти.
- `GET /personalities` — видимі характери плюс поточні характери персонажів користувача. `GET /tts-voices?gender=female|male` — видимі голоси.
- `POST /tts-voices/{code}/preview` `{intonation}` — короткий зразок голосу у форматі `TTS_FORMAT`. Зразки кешуються в Redis на 7 днів, тож повторне прослуховування безкоштовне.
- Помилки вибору повертають 422 з `detail {message, field, code}`: для `voice` це `wrong_gender`, `not_found` або `not_listed`, для `personality_id` — `not_found` або `not_listed`.

Фронтенд: сторінка **«Персонажі»** (`/companions`) зі списком і конструктором (стать, ім'я, голос з прослуховуванням, характер, інтонація). На ноутбуці список і конструктор стоять поруч, на телефоні конструктор відкривається замість списку. У шапці чату є кнопка з аватаром активного персонажа для швидкого перемикання.

`TTS_VOICE` і `TTS_INSTRUCTIONS` у `.env` лишилися лише запасними значеннями на випадок, коли активного персонажа немає. `AI_PERSONA` і файли `personas/` прибрано.

Деплой: `alembic upgrade head` (міграції `a1d4c7e2b958`, `b5e8d3f1c602`, `c9f2a6e4d871`, `d4a7b2e9f315`, `e2c8f5a1b704`), перезапустити бекенд, зібрати фронтенд. Рядок `AI_PERSONA` із серверного `.env` можна видалити.
