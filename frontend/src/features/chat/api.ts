import { ApiError, apiGet, apiPost, NetworkError } from '../../lib/api'

export type Room = { id: number; title: string; created_at: string }
export type Message = {
  id: number
  room_id: number
  user_id: number
  role: 'user' | 'assistant'
  content: string
  created_at: string
}

// Ті самі обмеження, що й у бекенді.
export const LIMITS = { titleMax: 200, contentMax: 4000, roomsPage: 100, messagesPage: 200 }

export function listRooms() {
  return apiGet<Room[]>(`/rooms?limit=${LIMITS.roomsPage}`)
}

export function createRoom(title: string) {
  return apiPost<Room>('/rooms', { title })
}

export function getRoom(roomId: number) {
  return apiGet<Room>(`/rooms/${roomId}`)
}

// Останні повідомлення кімнати в хронологічному порядку (старі зверху).
export async function listMessages(roomId: number) {
  const latest = await apiGet<Message[]>(`/rooms/${roomId}/messages?limit=${LIMITS.messagesPage}&order=desc`)
  return latest.reverse()
}

export function sendMessage(roomId: number, content: string) {
  return apiPost<Message>(`/rooms/${roomId}/messages`, { content })
}

// Зрозумілий текст помилки для інтерфейсу.
export function errorText(err: unknown) {
  if (err instanceof NetworkError) return 'Не вдається зв’язатися із сервером. Перевірте, чи запущений бекенд.'
  if (err instanceof ApiError && err.status === 422) return 'Перевірте введені дані'
  return 'Щось пішло не так. Спробуйте ще раз.'
}
