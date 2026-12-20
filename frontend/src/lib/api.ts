import { clearToken, getToken } from './auth'

// Базовий HTTP-клієнт для бекенду FastAPI.
export const API_URL = (import.meta.env.VITE_API_URL ?? 'http://localhost:8000').replace(/\/$/, '')

// Елемент помилки валідації FastAPI (422).
export type ValidationIssue = { loc: (string | number)[]; msg: string; type: string }

export class ApiError extends Error {
  status: number
  detail: unknown

  constructor(status: number, detail: unknown) {
    super(typeof detail === 'string' ? detail : `HTTP ${status}`)
    this.status = status
    this.detail = detail
  }
}

// Сервер недоступний (бекенд не запущений, CORS, немає мережі).
export class NetworkError extends Error {}

type Method = 'GET' | 'POST' | 'PATCH' | 'DELETE'

// Тіло: JSON-об'єкт або FormData (multipart, напр. аудіофайл).
// Додає `Authorization: Bearer <JWT>`, якщо токен є. На 401 із токеном
// стираємо його: сесія закінчилась, застосунок перекине на сторінку входу.
export async function apiRequest<T>(method: Method, path: string, body?: unknown): Promise<T> {
  const token = getToken()
  const headers: Record<string, string> = {}
  const isForm = body instanceof FormData
  // Для FormData Content-Type (з boundary) ставить сам браузер.
  if (body !== undefined && !isForm) headers['Content-Type'] = 'application/json'
  if (token) headers.Authorization = `Bearer ${token}`

  let res: Response
  try {
    res = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : isForm ? body : JSON.stringify(body),
    })
  } catch {
    throw new NetworkError('Network error')
  }

  if (res.status === 401 && token) clearToken()

  const data = res.status === 204 ? null : await res.json().catch(() => null)
  if (!res.ok) throw new ApiError(res.status, data?.detail ?? null)
  return data as T
}

export const apiGet = <T>(path: string) => apiRequest<T>('GET', path)
export const apiPost = <T>(path: string, body?: unknown) => apiRequest<T>('POST', path, body)
export const apiPatch = <T>(path: string, body: unknown) => apiRequest<T>('PATCH', path, body)
export const apiDelete = (path: string) => apiRequest<null>('DELETE', path)

// POST з JSON-тілом, відповідь бінарна (напр. аудіо зразка голосу). Помилки як у apiRequest.
export async function apiPostBlob(path: string, body: unknown): Promise<Blob> {
  const token = getToken()
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  if (token) headers.Authorization = `Bearer ${token}`

  let res: Response
  try {
    res = await fetch(`${API_URL}${path}`, { method: 'POST', headers, body: JSON.stringify(body) })
  } catch {
    throw new NetworkError('Network error')
  }

  if (res.status === 401 && token) clearToken()
  if (!res.ok) {
    const data = await res.json().catch(() => null)
    throw new ApiError(res.status, data?.detail ?? null)
  }
  return res.blob()
}
