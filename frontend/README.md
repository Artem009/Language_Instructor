# Frontend (React + Vite + TypeScript + Tailwind CSS)

Поки що тут лише сторінка реєстрації, яка звертається до `POST /users/register` бекенду.

## Запуск

```bash
# 1. Бекенд (в іншому терміналі), з кореня репозиторію:
docker compose up -d
cd backend && uvicorn app.main:app --reload   # http://localhost:8000

# 2. Фронтенд:
cd frontend
npm install
npm run dev                                   # http://localhost:5173
```

Адреса API береться з `VITE_API_URL` (за замовчуванням `http://localhost:8000`).
Щоб змінити: `cp .env.example .env.local` і відредагувати.

Інші команди: `npm run build` (збірка в `dist/`), `npm run lint`.

## Структура

- `src/lib/api.ts` — HTTP-клієнт (`apiPost`, `ApiError`, `NetworkError`).
- `src/components/` — спільні компоненти (`TextField`, іконки).
- `src/features/auth/` — реєстрація: API-виклик, валідація, форма, макет сторінки.
