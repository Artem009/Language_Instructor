import { apiPost } from '../../lib/api'

export type RegisterPayload = { name: string; email: string; password: string }
export type User = { id: number; name: string; email: string }

export function register(payload: RegisterPayload) {
  return apiPost<User>('/users/register', payload)
}
