# Changelog

Усі помітні зміни проєкту описуються в цьому файлі.
Формат базується на [Keep a Changelog](https://keepachangelog.com/uk/1.1.0/).

## [Unreleased]

### Додано

- **Модуль AI: репозиторій і сервіс** (`app/modules/ai/`): `AnthropicRepository.send(*, messages)` у `repository.py` — єдине місце, що звертається до API Anthropic (через `langchain-anthropic`, один клієнт на застосунок, створюється при першому запиті). Сервіс `generate_reply(*, messages, system=None)` перевіряє ключ (`AIKeyNotConfigured`), збирає діалог і системний промпт, викликає репозиторій і перетворює помилки API на `AIRequestFailed`. Модель і ключ задаються в `.env` у корені: `AI_MODEL` (за замовчуванням `claude-haiku-5-5`, Claude Haiku 5.5) і `ANTHROPIC_API_KEY`. Роутера й зв'язку з чатами поки немає.

- **Вхід, дашборд і чати у фронтенді**:
  - Сторінка входу `/login` у тому ж стилі, що й реєстрація; посилання між входом і реєстрацією працюють.
  - JWT зберігається в `localStorage` (`li:token`) і надсилається в `Authorization: Bearer`. Мінімальний роутер на History API (`/login`, `/register`, `/`, `/chats/:id`) із захистом маршрутів: без токена перекидає на вхід, з токеном сторінки входу й реєстрації ведуть на дашборд. Відповідь `401` стирає токен і повертає на вхід.
  - Після реєстрації користувач одразу авторизований і потрапляє на дашборд; зверху один раз з'являється вітальний тост, що закривається хрестиком (після перезавантаження вже не показується). Окремий екран успіху реєстрації прибрано.
  - Дашборд: ліворуч список чатів (кімнат) і кнопка «Новий чат» з полем назви, внизу ім'я, email і кнопка виходу (`POST /users/logout`). Праворуч вибраний чат: стрічка повідомлень (останні 200), поле вводу (Enter надсилає, Shift+Enter новий рядок). Без real-time: повідомлення додається після відповіді сервера. Адаптивно для телефона (список і чат на окремих екранах).
  - Порожні поля форм більше не підсвічуються при втраті фокусу (лише при відправці), щоб форма не «стрибала» під курсором.

- **Фронтенд на React** (`frontend/`): Vite + React 19 + TypeScript + Tailwind CSS 4, шрифт Inter підключено локально (`@fontsource-variable/inter`), без сторонніх сервісів. Сторінка реєстрації: бренд-панель з прикладом розмови (на десктопі), форма з іменем, email і паролем, перевірка полів як у бекенді, індикатор надійності пароля, показ/приховування пароля, стан завантаження, помилки `409` (email зайнятий), `422` і недоступного сервера, екран успіху. Адаптивна для телефона. Адреса API у `VITE_API_URL`. Запуск: `cd frontend && npm install && npm run dev`.
- **CORS у бекенді**: `CORSMiddleware` з дозволеними адресами з `CORS_ORIGINS` (за замовчуванням Vite dev-сервер `http://localhost:5173`).
- **Docker Compose з Postgres 17** (`64eeadb`): база для розробки на порту 5432 (дані у volume `db_data`) і окрема тестова база на 5433 (профіль `test`, дані в пам'яті). Налаштування через `.env`, шаблон у `.env.example`, `.env` у `.gitignore`.
- **Backend на FastAPI з health-чеком** (`4cd75cd`): `GET /health` повертає `OK` зі статусом 200.
- **Підключення до БД через SQLAlchemy 2** (`5696e29`): async-рушій з asyncpg, фабрика сесій, залежність `get_db`, закриття пулу при зупинці. Ендпоінт `GET /health/db` перевіряє зв'язок з базою.
- **Модульна архітектура за зразком Nest.js** (`b9a8e0d`): `app/core` (конфіг, база) і `app/modules/<назва>` (router, service, models, schemas).
- **Alembic і міграція таблиці `users`** (`23a422b`): колонки `id`, `name`, `email` (унікальний), `password` (лише хеш).
- **Реєстрація `POST /users/register`** (`dc47b54`): валідація email і пароля (8–128 символів), хешування Argon2id, відповідь `201` без пароля, `409` для зайнятого email.
- **Міграція таблиці `sessions`** (`961d0ea`): `id` (випадковий UUID, він же ідентифікатор сесії), `user_id` (зовнішній ключ на `users`, каскадне видалення), `created_at`, `expires_at`.
- **Сервіс сесій** (`d0edc00`): `create_session` і `delete_session`; термін дії задається `SESSION_TTL_DAYS` (за замовчуванням 30 днів). Додано реєстр моделей `app/models.py`.
- **Логін `POST /users/login`** (`77dbeaf`): перевірка пароля, створення сесії, відповідь `{"access_token": "..."}` з JWT (HS256), у якому лише id сесії. Без cookies. `401` з однаковим повідомленням для неправильного email чи пароля. Потрібен `JWT_SECRET` у `.env`.
- **Профіль `GET /users/me`**: повертає `id`, `name`, `email` поточного користувача (без пароля). Авторизація через `Authorization: Bearer <JWT>`; перевикористовувана залежність `get_current_user` (`app/modules/sessions/dependencies.py`) повертає `401`, якщо токена немає, він невалідний, сесії не існує або вона прострочена.
- **Репозиторії** `UserRepository` (`get_by_id` повертає користувача без пароля (`UserRead`), `get_password_by_email` повертає лише `id` і хеш пароля (`UserCredentials`), `add`) і `SessionRepository` (`get`, `add`, `delete`) у файлах `repository.py` модулів users і sessions. Commit робить не репозиторій, а сервіс.
- **Core-модуль Redis** (`app/core/redis.py`): спільний async-клієнт `redis.asyncio` з `REDIS_URL`, залежність `get_redis`, закриття з'єднання при зупинці застосунку. Ключів і репозиторіїв поки немає.
- **Redis-репозиторії** `SessionRedisRepository` (`sessions/redis_repository.py`) і `UserRedisRepository` (`users/redis_repository.py`), лише `set` / `get` / `delete`. Ключі: `li:session:{session_id}` -> об'єкт `{"user_id": N}` (схема `SessionCacheData`, розширювана), `li:user:{user_id}` -> дані користувача без пароля (`UserRead`). TTL обох ключів рахується до `expires_at` сесії.
- **Міграція таблиці `rooms`**: `id` (integer), `title` (до 200 символів), `created_at` (з часовим поясом, за замовчуванням `now()`). Модель у `app/modules/rooms/models.py`, зареєстрована в `app/models.py`.
- **Міграція таблиці `room_members`** (many-to-many users ↔ rooms): `room_id` (FK на `rooms`, каскадне видалення), `user_id` (FK на `users`, каскадне видалення, окремий індекс), `joined_at` (з часовим поясом, `now()`), складений первинний ключ `(room_id, user_id)`. Модель в окремому модулі `app/modules/room_members/`.
- **Модуль rooms** (`schemas.py`, `repository.py`, `service.py`): схеми `RoomCreate` / `RoomRead`, `RoomRepository` (`get_by_id`, `add`), сервіси `create_room` і `get_room`. Ендпоінтів поки немає; список кімнат користувача буде в модулі room_members (пункт 1.4).
- **Модуль room_members** (`repository.py`, `service.py`): `RoomMemberRepository` (`add` через `ON CONFLICT DO NOTHING`, `exists`, `get_rooms_by_user_id`), сервіси `add_member` (повторне додавання не дає помилки, повертає `False`; неіснуюча кімната чи користувач дає `RoomOrUserNotFound`), `is_member`, `get_user_rooms` (список `RoomRead`, найновіші першими). Ендпоінтів поки немає.
- **Міграція таблиці `messages`**: `id`, `room_id` (FK на `rooms`, каскадне видалення), `user_id` (FK на `users`, каскадне видалення, індекс), `content` (text), `created_at` (з часовим поясом, `now()`). Індекс `(room_id, created_at)` для історії кімнати. Полів для AI поки немає. Модель у `app/modules/messages/models.py`.
- **Модуль messages** (`schemas.py`, `repository.py`, `service.py`): `MessageCreate` / `MessageRead`, `MessageRepository` (`add`, `get_last_by_room_id`), сервіси `create_message` і `get_room_messages` (останні N повідомлень у хронологічному порядку, за замовчуванням 50, максимум 200). Обидва сервіси перевіряють, що користувач є учасником кімнати, інакше `NotRoomMember`. Ендпоінтів і AI поки немає.
- **Модуль ai** (`app/modules/ai/`): сервіс `generate_reply(messages=..., system=...)` надсилає діалог моделі Claude Haiku 5.5 (`claude-haiku-5-5`) через LangChain (`langchain-anthropic`, `ChatAnthropic`) і повертає текст відповіді. Ключ у `ANTHROPIC_API_KEY` (порожній у `.env.example`), модель у `AI_MODEL`. Без ключа `AIKeyNotConfigured`, помилка API дає `AIRequestFailed`. Ендпоінтів і промптів поки немає.
- **Ендпоінти кімнат `/rooms`** (Bearer, модуль `app/modules/rooms/router.py`):
  - `POST /rooms` створює кімнату і додає автора в `room_members` в одній транзакції (репозиторії лише `flush`, сервіс робить один `commit`), відповідь `201`.
  - `GET /rooms?limit=20&offset=0` повертає кімнати поточного користувача, найновіші першими (`limit` 1–100).
  - `GET /rooms/{id}`, `PATCH /rooms/{id}` (`{"title": ...}`), `DELETE /rooms/{id}` (`204`).
  - Чужа або неіснуюча кімната дає `404`. Змінювати й видаляти може будь-який учасник (ролей власника поки немає).
  - Видалення в одній транзакції прибирає спершу повідомлення, потім зв'язки `room_members`, потім саму кімнату. Користувачів не чіпає.
  - Нові методи репозиторіїв: `RoomRepository.update_title` / `delete`, `RoomMemberRepository.delete_by_room_id`, `MessageRepository.delete_by_room_id`; `get_rooms_by_user_id` тепер з `limit` / `offset`. Сервіс `create_room` тепер приймає `user_id`.
- **Ендпоінти повідомлень `/rooms/{room_id}/messages`** (Bearer, модуль `app/modules/messages/router.py`). Поки лише повідомлення користувача, без AI:
  - `POST /rooms/{room_id}/messages` (`{"content": ...}`) зберігає повідомлення поточного користувача з `role = "user"`, відповідь `201`.
  - `GET /rooms/{room_id}/messages?limit=50&offset=0&order=desc` повертає повідомлення кімнати за датою створення: `desc` (найновіші першими, за замовчуванням) або `asc`; `limit` 1–200.
  - `GET /rooms/{room_id}/messages/{id}` (будь-який учасник кімнати), `PATCH /rooms/{room_id}/messages/{id}` (`{"content": ...}`), `DELETE /rooms/{room_id}/messages/{id}` (`204`). Змінювати й видаляти може лише автор повідомлення.
  - Чужа або неіснуюча кімната дає `404 Room not found`; неіснуюче повідомлення, повідомлення з іншої кімнати чи чуже (для зміни й видалення) дає `404 Message not found`.
  - Міграція `960942ee37fe`: колонка `messages.role` (`varchar(16)`, NOT NULL, за замовчуванням `'user'`, CHECK `role IN ('user', 'assistant')`); наявні рядки отримують `'user'`. Enum `MessageRole` у моделі, поле `role` у `MessageRead`.
  - Нові методи `MessageRepository`: `get_in_room`, `get_page_by_room_id`, `update_content`, `delete`. Нові сервіси `list_room_messages`, `get_message`, `update_message`, `delete_message`; схема `MessageUpdate`.

### Змінено

- **`POST /users/register` тепер одразу авторизує**: створює сесію (Postgres + ключі Redis) і повертає `{"access_token": "...", "user": {...}}`. Спільну логіку логіну й реєстрації винесено в сервіс `start_session(db, *, redis, user)` у модулі users.
- **Доступ до БД лише через репозиторії** (правило проєкту): `users/service.py`, `sessions/service.py` і `sessions/dependencies.py` більше не звертаються до SQLAlchemy напряму, а викликають `UserRepository` / `SessionRepository`. Сервіси лише керують транзакцією (`commit`/`rollback`). `get_current_user` тепер повертає `UserRead` (без пароля). Поведінка API не змінилася.
- **Коментарі-кроки в сервісах**: у багатокрокових функціях сервісів users і sessions додано заголовок функції та коментар для кожного кроку (`# ===== LOGIN =====`, `# ===== VERIFY PASSWORD =====` тощо). Логіка не змінилася.
- **Keyword-only аргументи**: у функціях сервісів і методах репозиторіїв users і sessions усі аргументи, крім `db` / `self`, передаються лише за іменем (через `*`), наприклад `create_session(db, user_id=...)`. Виклики в router і dependencies оновлено. Поведінка API не змінилася.
- **Redis 7 у Docker Compose**: сервіс `redis` на порту 6379 (`REDIS_PORT`), дані у volume `redis_data` (AOF), healthcheck через `redis-cli ping`. `REDIS_URL` у `.env.example`. У коді застосунку Redis поки не використовується.
- **Логін пише кеш у Redis**: після створення сесії `login_user` зберігає `li:session:{id}` -> `{"user_id": N}` і `li:user:{id}` -> дані користувача без пароля. TTL обох ключів до `expires_at` нової сесії; кожен логін перезаписує ключ користувача і так подовжує його TTL до останньої сесії, далі Redis прибирає його сам.
- **Перевірка токена через Redis**: `get_current_user` спершу читає `li:session:{id}` і `li:user:{id}` з Redis; при промаху бере дані з Postgres (з перевіркою `expires_at`) і докладає їх у Redis. TTL сесії до її `expires_at`, TTL користувача до `expires_at` його найновішої сесії (новий метод `SessionRepository.get_latest_expires_at`). Якщо обидва ключі є в кеші, Postgres не потрібен.
- **Logout `POST /users/logout`** (Bearer): видаляє лише поточну сесію (з токена) з Postgres і її ключ `li:session:{id}` з Redis, відповідь `204`. Ключ `li:user:{id}` не чіпаємо, він згорить по TTL. Інші сесії користувача працюють далі. Перевірку токена розділено на залежності `get_current_session` і `get_current_user`; `delete_session` тепер також чистить Redis.
