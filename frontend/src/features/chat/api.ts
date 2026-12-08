import { ApiError, apiGet, apiPost, NetworkError } from '../../lib/api'

export type Room = { id: number; title: string; created_at: string }
export type Message = {
  id: number
  room_id: number
  user_id: number | null // null для відповіді AI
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

// Повідомлення користувача і відповідь AI на нього.
export type MessageExchange = { user_message: Message; assistant_message: Message }

export function sendMessage(roomId: number, content: string) {
  return apiPost<MessageExchange>(`/rooms/${roomId}/messages`, { content })
}

// Повторити відповідь AI на останнє повідомлення, яке лишилося без відповіді.
export function retryReply(roomId: number) {
  return apiPost<Message>(`/rooms/${roomId}/messages/reply`)
}

// 502/503 від бекенду: AI не відповів, але повідомлення користувача вже збережене.
export function aiFailure(err: unknown): { userMessage: Message | null; text: string } | null {
  if (!(err instanceof ApiError) || (err.status !== 502 && err.status !== 503)) return null
  const detail = err.detail as { user_message?: Message | null } | null
  return {
    userMessage: detail?.user_message ?? null,
    text:
      err.status === 503
        ? 'AI не налаштований: додайте ANTHROPIC_API_KEY у .env бекенду.'
        : 'AI не відповів. Ваше повідомлення збережене, можна повторити.',
  }
}

// Зрозумілий текст помилки для інтерфейсу.
export function errorText(err: unknown) {
  if (err instanceof NetworkError) return 'Не вдається зв’язатися із сервером. Перевірте, чи запущений бекенд.'
  if (err instanceof ApiError && err.status === 422) return 'Перевірте введені дані'
  return 'Щось пішло не так. Спробуйте ще раз.'
}
