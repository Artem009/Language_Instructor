import { ApiError, apiGet, apiPatch, apiPost, NetworkError } from '../../lib/api'
import type { Level, User } from '../auth/api'

// Мова з таблиці languages. can_target / can_native: чи можна обрати в цій ролі.
export type Language = {
  code: string
  name_en: string
  name_native: string
  can_target: boolean
  can_native: boolean
}

// Доступні мови. Працює і без входу (реєстрація); після входу ще й поточні мови
// користувача, навіть приховані (з прапорцями false).
export function getLanguages() {
  return apiGet<Language[]>('/languages')
}

export type ProfilePatch = Partial<Pick<User, 'target_language' | 'native_language' | 'level'>>

export function updateProfile(patch: ProfilePatch) {
  return apiPatch<User>('/users/me', patch)
}

export function profileErrorText(err: unknown): string {
  if (err instanceof NetworkError) return 'Немає зв’язку із сервером'
  if (err instanceof ApiError && err.status === 422) {
    if (typeof err.detail === 'string') return 'Мова, яку вивчаєте, має відрізнятися від рідної'
    return 'Цю мову зараз не можна обрати'
  }
  return 'Не вдалося зберегти, спробуйте ще раз'
}

// Назавжди видаляє акаунт з усіма даними й завершує всі сесії. Невірний пароль: 403.
export function deleteAccount(password: string) {
  return apiPost<null>('/users/me/delete', { password })
}

export function deleteAccountErrorText(err: unknown): string {
  if (err instanceof NetworkError) return 'Немає зв’язку із сервером'
  if (err instanceof ApiError && err.status === 403) return 'Неправильний пароль'
  return 'Не вдалося видалити акаунт, спробуйте ще раз'
}

// Рівні CEFR з короткими поясненнями для списку.
export const LEVELS: { value: Level; label: string }[] = [
  { value: 'A1', label: 'A1 · Початковий' },
  { value: 'A2', label: 'A2 · Елементарний' },
  { value: 'B1', label: 'B1 · Середній' },
  { value: 'B2', label: 'B2 · Вище середнього' },
  { value: 'C1', label: 'C1 · Просунутий' },
  { value: 'C2', label: 'C2 · Вільне володіння' },
]
