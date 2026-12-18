import { ApiError, apiGet, NetworkError } from '../../lib/api'

export type DayStats = {
  date: string // YYYY-MM-DD у часовому поясі запиту
  user_messages: number
  assistant_messages: number
  hands_free_seconds: number
}

export type UserStats = {
  date_from: string
  date_to: string
  tz: string
  days: DayStats[]
  totals: { user_messages: number; assistant_messages: number; hands_free_seconds: number }
}

// Найдовший період, який приймає сервер.
export const STATS_MAX_DAYS = 366

// Часовий пояс браузера: межі днів рахуються за місцевим часом.
export function browserTimeZone() {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC'
  } catch {
    return 'UTC'
  }
}

export function getStats(from: string, to: string, tz = browserTimeZone()) {
  const q = new URLSearchParams({ from, to, tz })
  return apiGet<UserStats>(`/users/me/stats?${q}`)
}

export function statsErrorText(err: unknown) {
  if (err instanceof NetworkError) return 'Немає зв’язку із сервером'
  if (err instanceof ApiError && err.status === 422) return 'Перевірте дати: період до року, початок не пізніше кінця'
  return 'Не вдалося завантажити статистику'
}

// Дата YYYY-MM-DD у місцевому часі (без зсуву UTC).
export function isoDate(d: Date) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

export function addDays(iso: string, days: number) {
  const [y, m, d] = iso.split('-').map(Number)
  return isoDate(new Date(y, m - 1, d + days))
}

export function daysBetween(from: string, to: string) {
  const [a, b] = [from, to].map((s) => {
    const [y, m, d] = s.split('-').map(Number)
    return Date.UTC(y, m - 1, d)
  })
  return Math.round((b - a) / 86_400_000)
}
