import { ApiError, apiDelete, apiGet, apiPatch, apiPost, NetworkError } from '../../lib/api'
import { limitReached, limitText } from '../plans/api'

// Як персонаж тренує слова зі словника в цьому чаті: не тренує / найслабші / позначені галочкою.
export type VocabMode = 'off' | 'auto' | 'manual'
export type Room = { id: number; title: string; vocab_mode: VocabMode; created_at: string }
export type Message = {
  id: number
  room_id: number
  user_id: number | null // null для відповіді AI
  role: 'user' | 'assistant'
  content: string
  created_at: string
}

// Ті самі обмеження, що й у бекенді.
export const LIMITS = { titleMax: 200, contentMax: 4000, roomsPage: 100, messagesPage: 200, voiceMaxSeconds: 120 }

export function listRooms() {
  return apiGet<Room[]>(`/rooms?limit=${LIMITS.roomsPage}`)
}

export function createRoom(title: string) {
  return apiPost<Room>('/rooms', { title })
}

// Видаляє чат з усіма повідомленнями. 404 = його вже немає (видалили в іншій вкладці), це теж успіх.
export async function deleteRoom(roomId: number) {
  try {
    await apiDelete(`/rooms/${roomId}`)
  } catch (err) {
    if (!(err instanceof ApiError && err.status === 404)) throw err
  }
}

export function getRoom(roomId: number) {
  return apiGet<Room>(`/rooms/${roomId}`)
}

export function updateRoomVocabMode(roomId: number, vocabMode: VocabMode) {
  return apiPatch<Room>(`/rooms/${roomId}`, { vocab_mode: vocabMode })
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

// Голосове повідомлення: запис іде на сервер, там розпізнається, зберігається,
// AI відповідає й озвучує. audio_base64 = null, якщо озвучити не вдалося.
export type VoiceExchange = MessageExchange & { audio_base64: string | null; audio_mime: string | null }

// handsFreeSessionId: репліка з режиму розмови (рахується в хвилини, не в повідомлення).
export function sendVoice(roomId: number, audio: Blob, durationSeconds: number, handsFreeSessionId?: number) {
  const form = new FormData()
  const ext = audio.type.includes('wav')
    ? 'wav'
    : audio.type.includes('mp4')
      ? 'mp4'
      : audio.type.includes('ogg')
        ? 'ogg'
        : 'webm'
  form.append('audio', audio, `voice.${ext}`)
  form.append('duration_seconds', durationSeconds.toFixed(1))
  if (handsFreeSessionId !== undefined) form.append('hands_free_session_id', String(handsFreeSessionId))
  return apiPost<VoiceExchange>(`/rooms/${roomId}/voice`, form)
}

// Налаштування режиму вільних рук з кореневого .env (VOICE_SILENCE_MS тощо).
export type VoiceConfig = { silence_ms: number; min_speech_ms: number; vad_threshold: number }

export function getVoiceConfig() {
  return apiGet<VoiceConfig>('/voice/config')
}

// Сесія режиму розмови на сервері: час рахується від start до stop.
export type HandsFreeUsage = { used_seconds_today: number; limit_seconds: number | null }
export type HandsFreeStarted = HandsFreeUsage & { session_id: number }

export function startHandsFreeSession(roomId: number) {
  return apiPost<HandsFreeStarted>('/hands-free/start', { room_id: roomId })
}

export function stopHandsFreeSession(sessionId: number) {
  return apiPost<HandsFreeUsage>('/hands-free/stop', { session_id: sessionId })
}

// 409: сесія режиму розмови вже закрита (напр. закінчився ліміт хвилин або її закрили з іншої вкладки).
export function isHandsFreeInactive(err: unknown) {
  return err instanceof ApiError && err.status === 409
}

// Сервер не почув мовлення (шум, тиша): у режимі розмови це не привід зупинятися.
export function isNoSpeech(err: unknown) {
  return err instanceof ApiError && err.status === 422 && (err.detail === 'No speech recognized' || err.detail === 'Audio is empty')
}

// Помилки голосу, коли нічого не збереглося (повідомлення від AI-збою обробляє aiFailure).
export function voiceErrorText(err: unknown) {
  if (err instanceof ApiError) {
    if (err.status === 413) return 'Запис завеликий. Спробуйте коротше.'
    if (err.status === 415) return 'Браузер записав аудіо у форматі, який сервер не приймає.'
    if (err.status === 422) {
      if (err.detail === 'No speech recognized') return 'Не вдалося розібрати мовлення. Спробуйте ще раз, ближче до мікрофона.'
      if (err.detail === 'Audio is too long') return 'Запис задовгий.'
      return 'Не вдалося обробити запис.'
    }
    if (err.status === 503) return 'Розпізнавання мовлення не налаштоване: додайте OPENAI_API_KEY у .env бекенду.'
    if (err.status === 502) return 'Не вдалося розпізнати мовлення. Спробуйте ще раз.'
  }
  return errorText(err)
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
  const limit = limitReached(err)
  if (limit) return limitText(limit)
  if (err instanceof NetworkError) return 'Не вдається зв’язатися із сервером. Перевірте, чи запущений бекенд.'
  if (err instanceof ApiError && err.status === 422) return 'Перевірте введені дані'
  return 'Щось пішло не так. Спробуйте ще раз.'
}
