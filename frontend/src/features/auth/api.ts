import { apiGet, apiPost } from '../../lib/api'

export type RegisterPayload = { name: string; email: string; password: string }
export type LoginPayload = { email: string; password: string }
export type User = { id: number; name: string; email: string }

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
