import { ApiError, apiDelete, apiGet, apiPatch, apiPost, apiPostBlob, NetworkError } from '../../lib/api'

export type Gender = 'female' | 'male'

// Персонаж-співрозмовник. intonation = null: інтонація за замовчуванням з характеру.
export type Companion = {
  id: number
  name: string
  gender: Gender
  voice: string
  personality_id: number
  intonation: string | null
  is_active: boolean
  created_at: string
}

// Характер. is_listed = false: прихований (приходить, лише якщо вже стоїть у вашого персонажа).
export type Personality = {
  id: number
  code: string
  name: string
  description: string
  default_intonation: string
  is_listed: boolean
}

// Голос Gemini TTS. style: характер звучання англійською ("Youthful", "Warm").
export type Voice = {
  code: string
  gender: Gender
  style: string
  is_listed: boolean
}

export type CompanionInput = {
  name?: string | null
  gender?: Gender
  voice?: string
  personality_id?: number
  intonation?: string | null
}

export const listCompanions = () => apiGet<Companion[]>('/companions')
export const createCompanion = (data: CompanionInput) => apiPost<Companion>('/companions', data)
export const updateCompanion = (id: number, data: CompanionInput) => apiPatch<Companion>(`/companions/${id}`, data)
export const activateCompanion = (id: number) => apiPost<Companion>(`/companions/${id}/activate`)
export const deleteCompanion = (id: number) => apiDelete(`/companions/${id}`)
export const listPersonalities = () => apiGet<Personality[]>('/personalities')
export const listVoices = () => apiGet<Voice[]>('/tts-voices')

// Зразок голосу з інтонацією (кешується на сервері).
export const previewVoice = (code: string, intonation: string | null) =>
  apiPostBlob(`/tts-voices/${encodeURIComponent(code)}/preview`, { intonation })

// Імена за замовчуванням, як на сервері (DEFAULT_COMPANION_NAMES).
export const DEFAULT_NAMES: Record<Gender, string> = { female: 'Mariana', male: 'Adrian' }
export const GENDER_LABELS: Record<Gender, string> = { female: 'Жінка', male: 'Чоловік' }

// Як на сервері: літери будь-якої абетки, між словами один пробіл, дефіс чи апостроф.
const NAME_PATTERN = /^\p{L}+(?:[ '’-]\p{L}+)*$/u
export const NAME_MAX = 50
export const INTONATION_MAX = 500

export function normalizeName(value: string) {
  return value.trim().split(/\s+/).filter(Boolean).join(' ')
}

export function nameError(value: string): string | null {
  const name = normalizeName(value)
  if (!name) return null // порожньо = ім'я за замовчуванням
  if (name.length > NAME_MAX) return `Не довше ${NAME_MAX} символів`
  if (!NAME_PATTERN.test(name)) return 'Лише літери; між словами пробіл, дефіс або апостроф'
  return null
}

export function companionErrorText(err: unknown): string {
  if (err instanceof NetworkError) return 'Немає зв’язку із сервером'
  if (err instanceof ApiError) {
    if (err.status === 409) return 'Останнього персонажа видалити не можна'
    if (err.status === 404) return 'Персонажа не знайдено. Оновіть сторінку'
    if (err.status === 422) {
      const detail = err.detail as { field?: string; code?: string } | null
      if (detail && detail.field === 'voice') {
        return detail.code === 'wrong_gender' ? 'Цей голос іншої статі' : 'Цей голос зараз не можна обрати'
      }
      if (detail && detail.field === 'personality_id') return 'Цей характер зараз не можна обрати'
      return 'Перевірте ім’я та інтонацію'
    }
  }
  return 'Не вдалося зберегти, спробуйте ще раз'
}

export function previewErrorText(err: unknown): string {
  if (err instanceof NetworkError) return 'Немає зв’язку із сервером'
  if (err instanceof ApiError && err.status === 503) return 'Озвучення не налаштоване на сервері'
  return 'Не вдалося озвучити зразок'
}
