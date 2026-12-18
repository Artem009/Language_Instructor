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
