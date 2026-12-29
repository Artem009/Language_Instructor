import type { RegisterPayload } from './api'

// Текстові поля форми реєстрації (мови й рівень перевіряє validateLanguages).
export type TextValues = Pick<RegisterPayload, 'name' | 'email' | 'password'>

// Ті самі обмеження, що й у бекенді (UserRegister у backend/app/modules/users/schemas.py).
export const LIMITS = { nameMax: 100, emailMax: 255, passwordMin: 8, passwordMax: 128 }

export type FieldErrors = Partial<Record<keyof RegisterPayload, string>>

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export function validateField(field: keyof TextValues, value: string): string | undefined {
  switch (field) {
    case 'name':
      if (!value.trim()) return "Введіть ім'я"
      if (value.trim().length > LIMITS.nameMax) return `Не більше ${LIMITS.nameMax} символів`
      return
    case 'email':
      if (!value.trim()) return 'Введіть email'
      if (value.length > LIMITS.emailMax || !EMAIL_RE.test(value.trim())) return 'Схоже, в email помилка'
      return
    case 'password':
      if (!value) return 'Придумайте пароль'
      if (value.length < LIMITS.passwordMin) return `Мінімум ${LIMITS.passwordMin} символів`
      if (value.length > LIMITS.passwordMax) return `Не більше ${LIMITS.passwordMax} символів`
      return
  }
}

export function validateAll(values: TextValues): FieldErrors {
  const errors: FieldErrors = {}
  for (const field of ['name', 'email', 'password'] as const) {
    const error = validateField(field, values[field])
    if (error) errors[field] = error
  }
  return errors
}

export const SAME_LANGUAGES = 'Мова, яку вивчаєте, має відрізнятися від рідної'

export function validateLanguages(target: string, native: string): FieldErrors {
  const errors: FieldErrors = {}
  if (!target) errors.target_language = 'Оберіть мову'
  if (!native) errors.native_language = 'Оберіть мову'
  if (target && target === native) errors.target_language = SAME_LANGUAGES
  return errors
}

// Оцінка надійності пароля від 0 до 4 (лише підказка, бекенд вимагає тільки довжину).
export function passwordScore(password: string): number {
  if (!password) return 0
  let score = 0
  if (password.length >= LIMITS.passwordMin) score++
  if (password.length >= 12) score++
  if (/[a-z]/.test(password) && /[A-Z]/.test(password)) score++
  if (/\d/.test(password) && /[^A-Za-z0-9]/.test(password)) score++
  return Math.max(1, score)
}
