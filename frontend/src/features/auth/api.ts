import { apiGet, apiPost } from '../../lib/api'
import type { ConsentAccept } from '../consents/api'

export type LoginPayload = { email: string; password: string }
// Рівень за шкалою CEFR
export type Level = 'A1' | 'A2' | 'B1' | 'B2' | 'C1' | 'C2'
// target_language: мова, яку вивчає; native_language: рідна (коди з таблиці languages)
export type User = { id: number; name: string; email: string; target_language: string; native_language: string; level: Level }

export type RegisterPayload = {
  name: string
  email: string
  password: string
  target_language: string
  native_language: string
  level: Level
  // Без чинних версій усіх згод бекенд акаунт не створить.
  consents: ConsentAccept[]
}

// Реєстрація одразу авторизує: у відповіді користувач і токен.
export function register(payload: RegisterPayload) {
  return apiPost<{ user: User; access_token: string }>('/users/register', payload)
}

export function login(payload: LoginPayload) {
  return apiPost<{ access_token: string }>('/users/login', payload)
}

export function getMe() {
  return apiGet<User>('/users/me')
}

export function logout() {
  return apiPost<null>('/users/logout')
}
