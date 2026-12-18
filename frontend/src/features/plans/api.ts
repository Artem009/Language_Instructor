import { ApiError, apiGet, NetworkError } from '../../lib/api'

// Тарифний план (таблиця plans). null у ліміті = без обмеження.
export type Plan = {
  id: number
  code: string
  name: string
  dictionary_words_limit: number | null
  daily_messages_limit: number | null
  daily_voice_minutes_limit: number | null
}

// План користувача й використання за сьогодні (UTC).
export type Usage = {
  plan: Plan
  messages: { used: number; limit: number | null }
  hands_free: { used_seconds: number; limit_seconds: number | null }
  dictionary: { used: number; limit: number | null }
  resets_at: string
}

export function getPlans() {
  return apiGet<Plan[]>('/plans')
}

export function getUsage() {
  return apiGet<Usage>('/users/me/usage')
}

export function plansErrorText(err: unknown): string {
  if (err instanceof NetworkError) return 'Немає зв’язку із сервером'
  if (err instanceof ApiError) return 'Не вдалося завантажити тарифи'
  return 'Щось пішло не так, спробуйте ще раз'
}

// Опис вичерпаного ліміту з відповіді 429 (однаковий для всіх лімітів).
export type LimitCode = 'daily_messages' | 'daily_hands_free' | 'dictionary_words'
export type LimitDetail = {
  code: LimitCode
  message: string
  limit: number
  used: number
  unit: 'messages' | 'seconds' | 'words'
  plan: string
  resets_at: string | null
}

// 429 з описом ліміту або null, якщо помилка інша.
export function limitReached(err: unknown): LimitDetail | null {
  if (!(err instanceof ApiError) || err.status !== 429) return null
  const detail = err.detail as Partial<LimitDetail> | null
  return detail && typeof detail.code === 'string' ? (detail as LimitDetail) : null
}

const clockFormat = new Intl.DateTimeFormat('uk-UA', { hour: '2-digit', minute: '2-digit' })

// Коли оновиться денний ліміт, у місцевому часі: «о 02:00».
export function resetTimeText(resetsAt: string) {
  return `о ${clockFormat.format(new Date(resetsAt))}`
}

// Секунди -> «10 хв» або «1 год 05 хв».
export function formatMinutes(seconds: number): string {
  const minutes = Math.floor(seconds / 60)
  if (minutes < 60) return `${minutes} хв`
  return `${Math.floor(minutes / 60)} год ${String(minutes % 60).padStart(2, '0')} хв`
}

// Зрозумілий текст про вичерпаний ліміт.
export function limitText(detail: LimitDetail): string {
  const reset = detail.resets_at ? ` Оновиться ${resetTimeText(detail.resets_at)}.` : ''
  switch (detail.code) {
    case 'daily_messages':
      return `Ліміт повідомлень на сьогодні вичерпано (${detail.limit}).${reset}`
    case 'daily_hands_free':
      return `Час режиму розмови на сьогодні вичерпано (${formatMinutes(detail.limit)}).${reset}`
    case 'dictionary_words':
      return `Словник заповнений (${detail.limit} слів). Видаліть слово, щоб додати нове.`
    default:
      return 'Ліміт тарифу вичерпано.'
  }
}
