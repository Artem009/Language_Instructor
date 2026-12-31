import { useCallback, useEffect, useLayoutEffect, useRef, useState, type FormEvent, type KeyboardEvent, type ReactNode } from 'react'
import { AlertIcon, ArrowLeftIcon, ChatIcon, MicIcon, SendIcon, SpeakerIcon, SpinnerIcon, StopIcon, WaveIcon } from '../../components/icons'
import { Link } from '../../components/Link'
import { ApiError } from '../../lib/api'
import { languageBy } from '../../lib/languageName'
import {
  aiFailure,
  errorText,
  getRoom,
  getVoiceConfig,
  isHandsFreeInactive,
  isNoSpeech,
  LIMITS,
  listMessages,
  retryReply,
  sendMessage,
  sendVoice,
  startHandsFreeSession,
  stopHandsFreeSession,
  updateRoomVocabMode,
  voiceErrorText,
  type Message,
  type Room,
  type VocabMode,
  type VoiceConfig,
} from './api'
import { formatMinutes, getUsage, limitReached, limitText, resetTimeText } from '../plans/api'
import { useReplyAudio } from './useReplyAudio'
import { recordingSupported, useRecorder, type Recording } from './useRecorder'
import { useVad, vadSupported } from './useVad'
import { useWakeLock } from './useWakeLock'
import { ReadableText, type PickedWord } from '../vocabulary/ReadableText'
import { WordPopup } from '../vocabulary/WordPopup'
import { useReadingMode } from '../vocabulary/useReadingMode'
import { CompanionSwitcher } from '../companions/CompanionSwitcher'
import { VocabModeMenu } from '../vocabulary/VocabModeMenu'

const timeFormat = new Intl.DateTimeFormat('uk-UA', { hour: '2-digit', minute: '2-digit' })

type State =
  | { status: 'loading' }
  | { status: 'error'; message: string; notFound?: boolean }
  | { status: 'ready'; room: Room; messages: Message[] }

// Своє повідомлення, поки сервер його не зберіг: текст або голос, який ще розпізнається.
type Pending = { kind: 'text'; content: string } | { kind: 'voice' }

// Денний ліміт повідомлень: скільки використано (текст і мікрофон), ліміт (null = без обмеження).
type MessagesQuota = { used: number; limit: number | null; resetsAt: string }

// Таймер режиму розмови за сьогодні: сума з сервера на старті + час поточної сесії.
type HandsFreeClock = { baseSeconds: number; limitSeconds: number | null; startedAt: number | null }

// Стан відповіді AI: немає запиту, AI «друкує», або відповідь не вдалася (можна повторити).
type Reply = { status: 'idle' } | { status: 'typing' } | { status: 'failed'; text: string }

// Вибраний чат: стрічка повідомлень і поле вводу. Без real-time: повідомлення користувача
// показуємо одразу (напівпрозорим), а відповідь AI додаємо, коли її поверне сервер.
export function ChatPanel({ roomId, targetLanguage }: { roomId: number; targetLanguage: string }) {
  const [state, setState] = useState<State>({ status: 'loading' })
  const [attempt, setAttempt] = useState(0)
  const [pending, setPending] = useState<Pending | null>(null)
  const [reply, setReply] = useState<Reply>({ status: 'idle' })
  const scrollRef = useRef<HTMLDivElement>(null)
  const replyAudio = useReplyAudio()
  // Режим розмови (вільні руки): мікрофон слухає сам, VAD визначає кінець фрази.
  const [handsFree, setHandsFree] = useState(false)
  const [handsFreeError, setHandsFreeError] = useState<string | null>(null)
  // Режим вимкнувся через ліміт хвилин: під текстом помилки посилання на тарифи.
  const [handsFreeLimitHit, setHandsFreeLimitHit] = useState(false)
  // Помилка в циклі: мікрофон на паузі, доки не натиснуть «Продовжити» або «Стоп».
  const [loopError, setLoopError] = useState<string | null>(null)
  // Дрібниця, через яку не варто зупинятися (напр. VAD спрацював на шум, а мовлення не було).
  const [loopNotice, setLoopNotice] = useState<string | null>(null)
  const [manualRecording, setManualRecording] = useState(false)
  const [voiceConfig, setVoiceConfig] = useState<VoiceConfig | null>(null)
  // Сесія режиму розмови на сервері (id передається в кожну репліку) і таймер за день.
  const handsFreeSessionRef = useRef<number | null>(null)
  const [handsFreeClock, setHandsFreeClock] = useState<HandsFreeClock | null>(null)
  const [quota, setQuota] = useState<MessagesQuota | null>(null)
  // Актуальне значення handsFree для асинхронного циклу (після await стан у замиканні застарілий).
  const handsFreeRef = useRef(false)
  useEffect(() => {
    handsFreeRef.current = handsFree
  }, [handsFree])
  // Режим читання (великий шрифт, слова натискаються) і натиснуте слово (для попапу словника).
  const [reading, setReading] = useReadingMode()
  const [picked, setPicked] = useState<PickedWord | null>(null)
  const closePicked = useCallback(() => setPicked(null), [])
  const vad = useVad({ onPhrase: handlePhrase })
  // Поки увімкнено режим розмови, екран не гасне (руки зайняті, торкнутися нема як).
  const wakeLock = useWakeLock(handsFree)

  // Цикл режиму розмови: фраза -> мікрофон на паузу -> POST /rooms/{id}/voice -> граємо
  // відповідь до кінця -> знову слухаємо. Перебити AI голосом не можна: мікрофон на паузі.
  // Будь-яка помилка ставить цикл на паузу: мікрофон не слухає, на панелі великий текст помилки.
  async function handlePhrase(recording: Recording) {
    // ===== PAUSE MIC =====
    await vad.pause()
    setLoopNotice(null)
    try {
      // ===== SEND PHRASE, WAIT FOR REPLY =====
      // Якщо поки думали натиснули «Стоп», відповідь не озвучуємо.
      const { playback, aiError } = await sendVoiceMessage(recording, {
        shouldPlay: () => handsFreeRef.current,
        handsFreeSessionId: handsFreeSessionRef.current ?? undefined,
      })
      // Фраза збереглася, але AI не відповів: пауза (у чаті є кнопка «Повторити»).
      if (aiError) return pauseLoop(aiError)
      // ===== PLAY REPLY TO THE END =====
      await playback
    } catch (err) {
      // Не розпізнано мовлення (шум, кашель, вода з крана): не зупиняємось, слухаємо далі.
      if (isNoSpeech(err)) {
        setLoopNotice('Не розчув. Повторіть, будь ласка.')
      } else if (limitReached(err)?.code === 'daily_hands_free') {
        // Хвилини на сьогодні закінчились: сервер уже закрив сесію, вимикаємо режим.
        await stopHandsFree(limitText(limitReached(err)!))
        setHandsFreeLimitHit(true)
        return
      } else if (isHandsFreeInactive(err)) {
        return stopHandsFree('Режим розмови завершено. Увімкніть його ще раз.')
      } else {
        // Нічого не збереглося (мережа, STT, формат, ключі): пауза.
        return pauseLoop(voiceErrorText(err))
      }
    }
    // ===== LISTEN AGAIN =====
    await resumeLoop()
  }

  function pauseLoop(text: string) {
    if (handsFreeRef.current) setLoopError(text)
  }

  // «Продовжити» після помилки, або наступне коло циклу.
  async function resumeLoop() {
    if (!handsFreeRef.current) return
    setLoopError(null)
    try {
      await vad.resume()
    } catch (err) {
      pauseLoop(`Мікрофон не вмикається. ${errorText(err)}`)
    }
  }

  // «Стоп» або перемикач: вимикаємо мікрофон, обриваємо озвучення відповіді й закриваємо
  // сесію на сервері (таймер зупиняється). reason: чому режим вимкнувся сам (покажемо під шапкою).
  async function stopHandsFree(reason?: string) {
    setHandsFree(false)
    handsFreeRef.current = false
    setLoopError(null)
    setLoopNotice(null)
    setHandsFreeError(reason ?? null)
    setHandsFreeLimitHit(false)
    replyAudio.stop()
    // Таймер зупиняємо одразу (локально), потім уточнюємо сумою з сервера.
    setHandsFreeClock((c) =>
      c && c.startedAt !== null
        ? { ...c, baseSeconds: c.baseSeconds + Math.floor((Date.now() - c.startedAt) / 1000), startedAt: null }
        : c,
    )
    const sessionId = handsFreeSessionRef.current
    handsFreeSessionRef.current = null
    await vad.stop()
    if (sessionId !== null) {
      stopHandsFreeSession(sessionId)
        .then((u) => setHandsFreeClock({ baseSeconds: u.used_seconds_today, limitSeconds: u.limit_seconds, startedAt: null }))
        .catch(() => {})
    }
  }

  async function toggleHandsFree() {
    if (handsFree) return stopHandsFree()
    setHandsFreeError(null)
    setHandsFreeLimitHit(false)
    setLoopError(null)
    setLoopNotice(null)
    setHandsFree(true)
    // Мікрофон не повинен записати голос AI з динаміків.
    replyAudio.stop()
    try {
      const config = voiceConfig ?? (await getVoiceConfig())
      setVoiceConfig(config)
      // Сесія на сервері: з неї рахується час режиму розмови (429, якщо хвилини на сьогодні закінчились).
      const started = await startHandsFreeSession(roomId)
      handsFreeSessionRef.current = started.session_id
      setHandsFreeClock({ baseSeconds: started.used_seconds_today, limitSeconds: started.limit_seconds, startedAt: Date.now() })
      await vad.start(config)
    } catch (err) {
      setHandsFree(false)
      handsFreeRef.current = false
      await vad.stop()
      const sessionId = handsFreeSessionRef.current
      handsFreeSessionRef.current = null
      if (sessionId !== null) stopHandsFreeSession(sessionId).catch(() => {})
      setHandsFreeClock((c) => (c ? { ...c, startedAt: null } : c))
      const limit = limitReached(err)
      setHandsFreeLimitHit(!!limit)
      setHandsFreeError(
        limit
          ? limitText(limit)
          : err instanceof DOMException && err.name === 'NotAllowedError'
            ? 'Немає доступу до мікрофона. Дозвольте його в налаштуваннях браузера.'
            : `Не вдалося увімкнути режим розмови. ${errorText(err)}`,
      )
    }
  }

  // Залишок повідомлень на сьогодні (без нього чат працює як завжди, ліміт перевіряє сервер).
  useEffect(() => {
    let cancelled = false
    getUsage()
      .then((u) => !cancelled && setQuota({ used: u.messages.used, limit: u.messages.limit, resetsAt: u.resets_at }))
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [roomId])

  // Пішли з чату з увімкненим режимом розмови: закриваємо сесію, щоб час не рахувався.
  useEffect(
    () => () => {
      const sessionId = handsFreeSessionRef.current
      handsFreeSessionRef.current = null
      if (sessionId !== null) stopHandsFreeSession(sessionId).catch(() => {})
    },
    [],
  )

  useEffect(() => {
    let cancelled = false
    Promise.all([getRoom(roomId), listMessages(roomId)])
      .then(([room, messages]) => {
        if (cancelled) return
        setState({ status: 'ready', room, messages })
        // Останнє повідомлення без відповіді (наприклад, AI тоді впав): пропонуємо повторити.
        if (messages.at(-1)?.role === 'user') {
          setReply({ status: 'failed', text: 'AI ще не відповів на останнє повідомлення.' })
        }
      })
      .catch(
        (err) =>
          !cancelled &&
          setState(
            err instanceof ApiError && err.status === 404
              ? { status: 'error', message: 'Чат не знайдено. Можливо, його видалили.', notFound: true }
              : { status: 'error', message: errorText(err) },
          ),
      )
    return () => {
      cancelled = true
    }
  }, [roomId, attempt])

  const messageCount = state.status === 'ready' ? state.messages.length : 0
  // Після завантаження, кожного нового повідомлення і зміни стану AI прокручуємо донизу.
  useLayoutEffect(() => {
    const el = scrollRef.current
    if (el) el.scrollTop = el.scrollHeight
  }, [messageCount, pending, reply.status])

  // Ще одне повідомлення зараховане в денний ліміт (текст або мікрофон).
  function countMessage() {
    setQuota((q) => (q ? { ...q, used: q.used + 1 } : q))
  }

  // Сервер відповів 429 на повідомлення: ліміт вичерпано, оновлюємо лічильник.
  function noteLimit(err: unknown) {
    const limit = limitReached(err)
    if (limit?.code === 'daily_messages') {
      setQuota((q) => ({ used: limit.limit, limit: limit.limit, resetsAt: limit.resets_at ?? q?.resetsAt ?? '' }))
    }
  }

  function append(...added: Message[]) {
    setState((s) => (s.status === 'ready' ? { ...s, messages: [...s.messages, ...added] } : s))
  }

  // Надсилає повідомлення й чекає відповіді AI. true: повідомлення збережене (поле можна очистити).
  // Помилку до збереження (мережа, 422) кидає далі, щоб поле вводу її показало.
  async function send(content: string): Promise<boolean> {
    setPending({ kind: 'text', content })
    setReply({ status: 'typing' })
    try {
      const { user_message, assistant_message } = await sendMessage(roomId, content)
      append(user_message, assistant_message)
      countMessage()
      setReply({ status: 'idle' })
      return true
    } catch (err) {
      const failure = aiFailure(err)
      if (failure?.userMessage) {
        append(failure.userMessage)
        countMessage()
        setReply({ status: 'failed', text: failure.text })
        return true
      }
      noteLimit(err)
      setReply({ status: 'idle' })
      throw err
    } finally {
      setPending(null)
    }
  }

  // Голосове повідомлення: те саме, що send, але текст повідомлення дає сервер (розпізнавання).
  // Помилку до збереження (тиша, формат, STT) кидає далі, щоб поле вводу її показало.
  // Повертає проміс відтворення відповіді (виконується, коли дограло; одразу, якщо аудіо немає)
  // і текст помилки AI, якщо повідомлення збереглося, а відповіді немає.
  async function sendVoiceMessage(
    { blob, durationSeconds }: Recording,
    {
      shouldPlay = () => true,
      handsFreeSessionId,
    }: { shouldPlay?: () => boolean; handsFreeSessionId?: number } = {},
  ): Promise<{ playback: Promise<void>; aiError: string | null }> {
    // Мікрофон (без сесії режиму розмови) рахується в денний ліміт повідомлень.
    const counted = handsFreeSessionId === undefined
    // Розпізнавання й відповідь AI йдуть одним запитом: показуємо «розпізнаю» і «друкує…» разом.
    setPending({ kind: 'voice' })
    setReply({ status: 'typing' })
    try {
      const { user_message, assistant_message, audio_base64, audio_mime } = await sendVoice(
        roomId,
        blob,
        durationSeconds,
        handsFreeSessionId,
      )
      append(user_message, assistant_message)
      if (counted) countMessage()
      setReply({ status: 'idle' })
      const playback =
        audio_base64 && audio_mime
          ? replyAudio.add(assistant_message.id, audio_base64, audio_mime, { autoplay: shouldPlay() })
          : Promise.resolve()
      return { playback, aiError: null }
    } catch (err) {
      const failure = aiFailure(err)
      if (failure?.userMessage) {
        append(failure.userMessage)
        if (counted) countMessage()
        setReply({ status: 'failed', text: failure.text })
        return { playback: Promise.resolve(), aiError: failure.text }
      }
      noteLimit(err)
      setReply({ status: 'idle' })
      throw err
    } finally {
      setPending(null)
    }
  }

  // Режим тренування слів: показуємо новий одразу, при помилці повертаємо старий.
  async function changeVocabMode(vocabMode: VocabMode) {
    if (state.status !== 'ready') return
    const previous = state.room.vocab_mode
    const setMode = (mode: VocabMode) =>
      setState((s) => (s.status === 'ready' ? { ...s, room: { ...s.room, vocab_mode: mode } } : s))
    setMode(vocabMode)
    try {
      await updateRoomVocabMode(roomId, vocabMode)
    } catch (err) {
      setMode(previous)
      throw new Error(errorText(err))
    }
  }

  async function retry() {
    setReply({ status: 'typing' })
    try {
      append(await retryReply(roomId))
      setReply({ status: 'idle' })
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        // Відповідь уже є (наприклад, з іншої вкладки): просто перезавантажуємо чат.
        setReply({ status: 'idle' })
        setAttempt((n) => n + 1)
        return
      }
      setReply({ status: 'failed', text: aiFailure(err)?.text ?? errorText(err) })
    }
  }

  if (state.status !== 'ready') {
    return (
      <>
        <ChatHeader title={state.status === 'loading' ? '' : 'Чат'} />
        <div className="flex flex-1 flex-col items-center justify-center gap-3 px-6 text-center">
          {state.status === 'loading' ? (
            <SpinnerIcon className="size-7 animate-spin text-indigo-500" />
          ) : (
            <>
              <AlertIcon className="size-8 text-slate-300" />
              <p className="max-w-sm text-slate-600">{state.message}</p>
              {!state.notFound && (
                <button
                  type="button"
                  onClick={() => {
                    setState({ status: 'loading' })
                    setAttempt((n) => n + 1)
                  }}
                  className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50"
                >
                  Спробувати ще раз
                </button>
              )}
            </>
          )}
        </div>
      </>
    )
  }

  const { room, messages } = state

  return (
    <>
      <ChatHeader
        title={room.title}
        action={
          <>
            <CompanionSwitcher />
            <VocabModeMenu mode={room.vocab_mode} onChange={changeVocabMode} />
            <ReadingToggle
              on={reading}
              onToggle={() => {
                setReading(!reading)
                setPicked(null)
              }}
            />
            {vadSupported() && (
              <HandsFreeToggle
                on={handsFree}
                // Поки вмикається (конфіг, модель, дозвіл на мікрофон), перемикач не чіпаємо.
                disabled={manualRecording || (handsFree && (vad.status === 'idle' || vad.status === 'loading'))}
                onToggle={toggleHandsFree}
              />
            )}
          </>
        }
      />
      <div
        ref={scrollRef}
        // Поки відкритий попап слова (на телефоні знизу), даємо стрічці місце під ним,
        // щоб останні повідомлення можна було прокрутити вище попапу.
        className={`min-h-0 flex-1 overflow-y-auto overscroll-contain bg-slate-50 px-4 py-6 sm:px-8 ${
          reading && picked ? 'pb-72 sm:pb-72' : ''
        }`}
      >
        {messages.length === 0 && pending === null ? (
          <div className="flex h-full flex-col items-center justify-center text-center">
            <div className="mb-4 flex size-14 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-100 to-fuchsia-100 text-indigo-600">
              <ChatIcon className="size-7" />
            </div>
            <p className="font-medium text-slate-700">Тут поки тихо</p>
            <p className="mt-1 max-w-xs text-sm text-slate-500">Напишіть перше повідомлення {languageBy(targetLanguage)}. Помилятися можна!</p>
            <p className="mt-5 max-w-xs rounded-xl bg-white px-4 py-3 text-xs leading-relaxed text-slate-500 ring-1 ring-slate-200">
              Вам відповідає AI, а не людина. Не пишіть і не кажіть паролів, номерів карток і документів, відомостей про здоров’я та даних
              інших людей.
            </p>
          </div>
        ) : (
          <ul className="mx-auto flex max-w-3xl flex-col gap-3">
            {messages.map((m) => (
              <MessageBubble
                key={m.id}
                message={m}
                reading={reading}
                picked={picked}
                onPick={setPicked}
                audio={
                  replyAudio.has(m.id)
                    ? { playing: replyAudio.playingId === m.id, onToggle: () => replyAudio.toggle(m.id) }
                    : undefined
                }
              />
            ))}
            {pending?.kind === 'text' && <PendingBubble content={pending.content} />}
            {pending?.kind === 'voice' && <TranscribingBubble />}
            {reply.status === 'typing' && <TypingBubble />}
            {reply.status === 'failed' && <ReplyFailed text={reply.text} onRetry={retry} />}
          </ul>
        )}
      </div>
      {handsFree ? (
        <HandsFreePanel
          targetLanguage={targetLanguage}
          stage={
            loopError
              ? 'error'
              : reply.status === 'typing'
              ? 'thinking'
              : replyAudio.playingId !== null
                ? 'replying'
                : vad.status === 'idle'
                  ? 'loading'
                  : // Між «Говорить» і «Слухаю» мікрофон ще мить на паузі: не блимаємо написом «Пауза».
                    vad.status === 'paused'
                    ? 'listening'
                    : vad.status
          }
          silenceMs={voiceConfig?.silence_ms ?? null}
          screenMaySleep={wakeLock === 'unavailable'}
          error={loopError}
          notice={loopNotice}
          clock={handsFreeClock}
          onResume={resumeLoop}
          onStop={() => stopHandsFree()}
        />
      ) : (
        handsFreeError && (
          <p role="alert" className="flex shrink-0 flex-wrap items-center justify-center gap-x-1.5 gap-y-1 border-t border-rose-200 bg-rose-50 px-4 py-2 text-center text-sm text-rose-700">
            <AlertIcon className="size-4 shrink-0" />
            {handsFreeError}
            {handsFreeLimitHit && (
              <Link href="/plans" className="font-medium underline underline-offset-2">
                Тарифи
              </Link>
            )}
          </p>
        )
      )}
      {reading && picked && (
        <WordPopup key={`${picked.messageId}:${picked.start}`} picked={picked} onClose={closePicked} />
      )}
      <Composer
        busy={reply.status === 'typing'}
        quota={quota}
        micDisabled={handsFree}
        onRecordingChange={setManualRecording}
        onSend={send}
        onVoice={async (recording) => {
          await sendVoiceMessage(recording)
        }}
        onRecordStart={replyAudio.stop}
      />
    </>
  )
}

function ChatHeader({ title, action }: { title: string; action?: ReactNode }) {
  return (
    <header className="relative z-20 flex h-16 shrink-0 items-center gap-2 border-b border-slate-200/80 bg-white/80 px-3 backdrop-blur sm:px-6">
      <Link
        href="/"
        aria-label="До списку чатів"
        className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 md:hidden"
      >
        <ArrowLeftIcon className="size-5" />
      </Link>
      <h1 className="min-w-0 flex-1 truncate text-[17px] font-semibold tracking-tight text-slate-900">{title}</h1>
      {action}
    </header>
  )
}

// Перемикач «Режим читання» в шапці чату: великий шрифт, слова можна натискати.
function ReadingToggle({ on, onToggle }: { on: boolean; onToggle: () => void }) {
  return (
    <button
      type="button"
      aria-pressed={on}
      aria-label="Режим читання"
      onClick={onToggle}
      title="Режим читання: великий шрифт, натисніть слово, щоб додати в словник"
      className={`flex shrink-0 items-center gap-1.5 rounded-xl border px-3 py-2 text-sm font-medium transition focus-visible:ring-4 focus-visible:ring-indigo-200 focus-visible:outline-none ${
        on
          ? 'border-transparent bg-amber-100 text-amber-900 ring-1 ring-amber-300'
          : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
      }`}
    >
      <span aria-hidden className="text-[15px] leading-none font-semibold tracking-tight">
        A<span className="text-[11px]">a</span>
      </span>
      <span className="hidden sm:inline">Читання</span>
    </button>
  )
}

// Перемикач «Режим розмови» в шапці чату.
function HandsFreeToggle({ on, disabled, onToggle }: { on: boolean; disabled: boolean; onToggle: () => void }) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={on}
      aria-label="Режим розмови"
      onClick={onToggle}
      disabled={disabled}
      title={disabled && !on ? 'Спершу завершіть голосовий запис' : 'Режим розмови'}
      className={`flex shrink-0 items-center gap-2 rounded-xl border px-2.5 py-2 text-sm font-medium transition focus-visible:ring-4 sm:px-3 focus-visible:ring-indigo-200 focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-50 ${
        on
          ? 'border-transparent bg-gradient-to-br from-indigo-600 to-fuchsia-600 text-white shadow-md shadow-indigo-500/25'
          : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
      }`}
    >
      <WaveIcon className="size-4" />
      {/* На телефоні лише іконка (увімкнений режим видно з кольору кнопки), щоб у шапці
          лишалося місце для назви чату. */}
      <span className="hidden sm:inline">Режим розмови</span>
      <span
        aria-hidden
        className={`relative hidden h-5 w-9 rounded-full transition sm:block ${on ? 'bg-white/30' : 'bg-slate-200'}`}
      >
        <span
          className={`absolute top-0.5 size-4 rounded-full bg-white shadow transition-all ${on ? 'left-[18px]' : 'left-0.5'}`}
        />
      </span>
    </button>
  )
}

type HandsFreeStage = 'loading' | 'listening' | 'speaking' | 'thinking' | 'replying' | 'paused' | 'error'

// Великі підписи, щоб було видно з іншого кінця кухні.
// Підказку для listening (якою мовою говорити) підставляє HandsFreePanel.
const STAGES: Record<HandsFreeStage, { title: string; hint: string; orb: string; text: string }> = {
  loading: { title: 'Вмикаю мікрофон…', hint: 'Дозвольте доступ, якщо браузер питає', orb: 'from-slate-400 to-slate-500', text: 'text-slate-600' },
  listening: { title: 'Слухаю', hint: '', orb: 'from-emerald-400 to-teal-500', text: 'text-emerald-700' },
  speaking: { title: 'Чую вас…', hint: 'Пауза завершить фразу', orb: 'from-rose-500 to-pink-500', text: 'text-rose-600' },
  thinking: { title: 'Думаю…', hint: 'Мікрофон на паузі', orb: 'from-indigo-500 to-violet-500', text: 'text-indigo-700' },
  replying: { title: 'Говорить…', hint: 'Мікрофон на паузі', orb: 'from-violet-500 to-fuchsia-500', text: 'text-violet-700' },
  paused: { title: 'Пауза', hint: 'Мікрофон на паузі', orb: 'from-slate-400 to-slate-500', text: 'text-slate-600' },
  error: { title: 'Пауза: помилка', hint: 'Мікрофон на паузі', orb: 'from-rose-500 to-red-600', text: 'text-rose-700' },
}

const formatSeconds = (ms: number) => `${(ms / 1000).toLocaleString('uk-UA', { maximumFractionDigits: 1 })} с`

// Великий індикатор режиму розмови над полем вводу: стан, підказка й кнопка «Стоп».
function HandsFreePanel({
  targetLanguage,
  stage,
  silenceMs,
  screenMaySleep,
  error,
  notice,
  clock,
  onResume,
  onStop,
}: {
  targetLanguage: string
  stage: HandsFreeStage
  silenceMs: number | null
  screenMaySleep: boolean
  error: string | null
  notice: string | null
  clock: HandsFreeClock | null
  onResume: () => void
  onStop: () => void
}) {
  const s = STAGES[stage]
  const hint =
    stage === 'listening'
      ? `Говоріть ${languageBy(targetLanguage)}`
      : stage === 'speaking' && silenceMs !== null
        ? `Пауза ${formatSeconds(silenceMs)} завершить фразу`
        : s.hint
  return (
    <section
      aria-label="Режим розмови"
      className="flex shrink-0 items-center gap-4 border-t border-slate-200/80 bg-gradient-to-r from-indigo-50 via-white to-fuchsia-50 px-4 py-4 sm:gap-6 sm:px-8 sm:py-5"
    >
      <div className="relative flex size-16 shrink-0 items-center justify-center sm:size-20">
        {(stage === 'listening' || stage === 'speaking') && (
          <span
            aria-hidden
            className={`absolute inset-0 animate-ping rounded-full bg-gradient-to-br opacity-30 ${s.orb} ${stage === 'listening' ? '[animation-duration:2s]' : ''}`}
          />
        )}
        <span
          className={`relative flex size-full items-center justify-center rounded-full bg-gradient-to-br text-white shadow-lg transition-colors ${s.orb}`}
        >
          {stage === 'loading' || stage === 'thinking' ? (
            <SpinnerIcon className="size-8 animate-spin" />
          ) : stage === 'replying' ? (
            <span aria-hidden className="flex h-8 items-center gap-1">
              {[0, 150, 300, 450, 600].map((delay) => (
                <span key={delay} className="animate-wave-bar h-full w-1.5 rounded-full bg-white" style={{ animationDelay: `${delay}ms` }} />
              ))}
            </span>
          ) : stage === 'error' ? (
            <AlertIcon className="size-8" />
          ) : (
            <MicIcon className="size-8" />
          )}
        </span>
      </div>
      <div aria-live="polite" className="min-w-0 flex-1">
        <p className={`text-2xl font-semibold tracking-tight sm:text-4xl ${s.text}`}>{s.title}</p>
        {stage !== 'error' && <p className="mt-0.5 text-sm text-slate-500 sm:text-base">{hint}</p>}
        {clock && <HandsFreeTimer clock={clock} />}
        {screenMaySleep && stage !== 'error' && (
          <p className="mt-0.5 text-xs text-amber-600 sm:text-sm">
            Браузер не дозволив тримати екран увімкненим: він може згаснути.
          </p>
        )}
        {stage === 'error' && error ? (
          // Велика помилка, щоб прочитати здалеку.
          <p role="alert" className="mt-1 text-lg font-medium text-rose-700 sm:text-2xl">
            {error}
          </p>
        ) : (
          notice &&
          stage === 'listening' && (
            <p className="mt-1 flex items-center gap-1.5 text-sm font-medium text-amber-700 sm:text-base">
              <AlertIcon className="size-4 shrink-0" />
              {notice}
            </p>
          )
        )}
      </div>
      <div className="flex shrink-0 flex-col gap-2 sm:flex-row">
        {stage === 'error' && (
          <button
            type="button"
            onClick={onResume}
            className="flex items-center justify-center gap-2 rounded-2xl bg-emerald-500 px-5 py-4 text-lg font-semibold text-white shadow-lg shadow-emerald-500/30 transition hover:bg-emerald-600 focus-visible:ring-4 focus-visible:ring-emerald-200 focus-visible:outline-none sm:px-7 sm:py-5 sm:text-xl"
          >
            <MicIcon className="size-6" />
            Продовжити
          </button>
        )}
        <button
          type="button"
          onClick={onStop}
          className="flex items-center justify-center gap-2 rounded-2xl bg-rose-500 px-5 py-4 text-lg font-semibold text-white shadow-lg shadow-rose-500/30 transition hover:bg-rose-600 focus-visible:ring-4 focus-visible:ring-rose-200 focus-visible:outline-none sm:px-7 sm:py-5 sm:text-xl"
        >
          <StopIcon className="size-6" />
          Стоп
        </button>
      </div>
    </section>
  )
}

const formatClock = (total: number) => {
  const h = Math.floor(total / 3600)
  const m = Math.floor((total % 3600) / 60)
  const s = total % 60
  const mm = h ? String(m).padStart(2, '0') : String(m)
  return `${h ? `${h}:` : ''}${mm}:${String(s).padStart(2, '0')}`
}

// Скільки часу в режимі розмови сьогодні: йде щосекунди, поки сесія відкрита.
function HandsFreeTimer({ clock }: { clock: HandsFreeClock }) {
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    if (clock.startedAt === null) return
    const id = window.setInterval(() => setNow(Date.now()), 1000)
    return () => window.clearInterval(id)
  }, [clock.startedAt])
  const running = clock.startedAt === null ? 0 : Math.max(0, Math.floor((now - clock.startedAt) / 1000))
  const total = clock.baseSeconds + running
  const limit = clock.limitSeconds
  const near = limit !== null && total >= limit * 0.8
  return (
    <p className={`mt-0.5 text-sm tabular-nums sm:text-base ${near ? 'font-medium text-amber-700' : 'text-slate-600'}`}>
      Сьогодні в розмові: <span className="font-semibold">{formatClock(total)}</span>
      {limit !== null && <> з {formatMinutes(limit)}</>}
    </p>
  )
}

type BubbleAudio = { playing: boolean; onToggle: () => void }

function MessageBubble({
  message,
  audio,
  reading,
  picked,
  onPick,
}: {
  message: Message
  audio?: BubbleAudio
  reading: boolean
  picked: PickedWord | null
  onPick: (word: PickedWord) => void
}) {
  const mine = message.role === 'user'
  return (
    <li className={`animate-fade-up flex flex-col ${mine ? 'items-end' : 'items-start'}`}>
      <div
        className={`max-w-[85%] rounded-2xl px-4 py-2.5 break-words whitespace-pre-wrap shadow-sm sm:max-w-[75%] ${
          reading ? 'text-[19px] leading-[1.85] sm:text-[20px]' : 'text-[15px] leading-relaxed'
        } ${
          mine
            ? 'rounded-br-md bg-gradient-to-br from-indigo-600 to-violet-600 text-white shadow-indigo-500/20'
            : 'rounded-bl-md border border-slate-200 bg-white text-slate-800'
        }`}
      >
        {reading ? (
          <ReadableText messageId={message.id} text={message.content} mine={mine} picked={picked} onPick={onPick} />
        ) : (
          message.content
        )}
      </div>
      <span className="mt-1 flex items-center gap-2 px-1 text-[11px] text-slate-400">
        {timeFormat.format(new Date(message.created_at))}
        {audio && (
          <button
            type="button"
            onClick={audio.onToggle}
            aria-pressed={audio.playing}
            aria-label={audio.playing ? 'Зупинити озвучення' : 'Прослухати ще раз'}
            className={`flex items-center gap-1 rounded-md px-1.5 py-0.5 font-medium transition hover:bg-slate-200/70 ${
              audio.playing ? 'text-indigo-600' : 'text-slate-500 hover:text-slate-700'
            }`}
          >
            {audio.playing ? <StopIcon className="size-3.5" /> : <SpeakerIcon className="size-3.5" />}
            {audio.playing ? 'Грає…' : 'Прослухати'}
          </button>
        )}
      </span>
    </li>
  )
}

// Голосове повідомлення, поки сервер його розпізнає.
function TranscribingBubble() {
  return (
    <li className="animate-fade-up flex flex-col items-end" aria-live="polite">
      <div className="flex items-center gap-2 rounded-2xl rounded-br-md bg-gradient-to-br from-indigo-600 to-violet-600 px-4 py-2.5 text-[15px] text-white/90 opacity-70 shadow-sm">
        <MicIcon className="size-4 shrink-0" />
        Розпізнаю…
        <SpinnerIcon className="size-4 shrink-0 animate-spin" />
      </div>
    </li>
  )
}

// Своє повідомлення, поки сервер його ще не зберіг.
function PendingBubble({ content }: { content: string }) {
  return (
    <li className="flex flex-col items-end opacity-60">
      <div className="max-w-[85%] rounded-2xl rounded-br-md bg-gradient-to-br from-indigo-600 to-violet-600 px-4 py-2.5 text-[15px] leading-relaxed break-words whitespace-pre-wrap text-white shadow-sm sm:max-w-[75%]">
        {content}
      </div>
    </li>
  )
}

// AI «друкує…»: три крапки, що підстрибують.
function TypingBubble() {
  return (
    <li className="animate-fade-up flex items-start" aria-live="polite">
      <div className="flex items-center gap-1 rounded-2xl rounded-bl-md border border-slate-200 bg-white px-4 py-3.5 shadow-sm">
        <span className="sr-only">AI друкує…</span>
        {[0, 150, 300].map((delay) => (
          <span
            key={delay}
            aria-hidden
            className="animate-typing-dot size-2 rounded-full bg-slate-400"
            style={{ animationDelay: `${delay}ms` }}
          />
        ))}
      </div>
    </li>
  )
}

function ReplyFailed({ text, onRetry }: { text: string; onRetry: () => void }) {
  return (
    <li role="alert" className="animate-fade-up flex items-start">
      <div className="flex max-w-[85%] flex-wrap items-center gap-x-3 gap-y-2 rounded-2xl rounded-bl-md border border-rose-200 bg-rose-50 px-4 py-2.5 text-sm text-rose-700 sm:max-w-[75%]">
        <span className="flex items-center gap-1.5">
          <AlertIcon className="size-4 shrink-0" />
          {text}
        </span>
        <button
          type="button"
          onClick={onRetry}
          className="rounded-lg border border-rose-200 bg-white px-3 py-1 font-medium text-rose-700 transition hover:bg-rose-100"
        >
          Повторити
        </button>
      </div>
    </li>
  )
}

const formatElapsed = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`

// busy: AI готує відповідь, поле вводу заблоковане.
function Composer({
  busy,
  quota,
  micDisabled,
  onRecordingChange,
  onSend,
  onVoice,
  onRecordStart,
}: {
  busy: boolean
  quota: MessagesQuota | null // денний ліміт повідомлень (null: ще не знаємо)
  micDisabled: boolean // увімкнено режим розмови: ручний мікрофон неактивний
  onRecordingChange: (recording: boolean) => void
  onSend: (content: string) => Promise<boolean>
  onVoice: (recording: Recording) => Promise<void>
  onRecordStart: () => void
}) {
  const [text, setText] = useState('')
  const [error, setError] = useState<string | null>(null)
  // Ліміт повідомлень на сьогодні вичерпано: текст і мікрофон вимкнені (режим розмови рахується окремо).
  const left = quota && quota.limit !== null ? Math.max(quota.limit - quota.used, 0) : null
  const exhausted = left === 0
  const inputRef = useRef<HTMLTextAreaElement>(null)
  const recorder = useRecorder({
    maxSeconds: LIMITS.voiceMaxSeconds,
    onDone: (recording) => onVoice(recording).catch((err) => setError(voiceErrorText(err))),
  })

  useEffect(() => onRecordingChange(recorder.recording), [recorder.recording, onRecordingChange])

  // Мікрофон-перемикач: перший клік вмикає запис, другий зупиняє й надсилає.
  async function toggleRecording() {
    if (recorder.recording) return recorder.stop()
    setError(null)
    // Мікрофон не повинен записати голос AI з динаміків.
    onRecordStart()
    try {
      await recorder.start()
    } catch {
      setError('Немає доступу до мікрофона. Дозвольте його в налаштуваннях браузера.')
    }
  }

  // Після відповіді AI повертаємо фокус у поле.
  useEffect(() => {
    if (!busy) inputRef.current?.focus()
  }, [busy])

  // Поле росте разом з текстом (до ~8 рядків).
  useLayoutEffect(() => {
    const el = inputRef.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`
  }, [text])

  async function submit(e?: FormEvent) {
    e?.preventDefault()
    const content = text.trim()
    if (!content || busy || exhausted) return
    setError(null)
    setText('')
    try {
      if (!(await onSend(content))) setText(content)
    } catch (err) {
      // Повідомлення не збереглося: повертаємо текст у поле.
      setText(content)
      setError(errorText(err))
    }
  }

  function onKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    // Enter надсилає, Shift+Enter переносить рядок.
    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault()
      submit()
    }
  }

  return (
    <form onSubmit={submit} className="shrink-0 border-t border-slate-200/80 bg-white px-4 py-3 sm:px-8 sm:py-4">
      <div className="mx-auto max-w-3xl">
        {exhausted && quota ? (
          <div role="status" className="mb-2 flex flex-wrap items-center gap-x-2 gap-y-1 rounded-xl bg-amber-50 px-3 py-2 text-sm text-amber-900 ring-1 ring-amber-200">
            <AlertIcon className="size-4 shrink-0" />
            <span className="min-w-0 flex-1">
              Ліміт повідомлень на сьогодні вичерпано ({quota.limit}).
              {quota.resetsAt && ` Оновиться ${resetTimeText(quota.resetsAt)}.`} Режим розмови має окремий ліміт.
            </span>
            <Link href="/plans" className="font-medium text-amber-900 underline underline-offset-2">
              Тарифи
            </Link>
          </div>
        ) : (
          error && (
            <p role="alert" className="mb-2 flex items-center gap-1.5 text-sm text-rose-600">
              <AlertIcon className="size-4 shrink-0" />
              {error}
            </p>
          )
        )}
        <div className="flex items-end gap-2 rounded-2xl border border-slate-200 bg-slate-50 p-1.5 pl-4 transition focus-within:border-indigo-300 focus-within:bg-white focus-within:ring-4 focus-within:ring-indigo-100">
          {recorder.recording ? (
            <p aria-live="polite" className="flex min-w-0 flex-1 items-center gap-2 py-2 text-[15px] leading-6 text-rose-600">
              <span aria-hidden className="size-2.5 shrink-0 animate-pulse rounded-full bg-rose-500" />
              Слухаю… {formatElapsed(recorder.elapsed)} / {formatElapsed(LIMITS.voiceMaxSeconds)}
            </p>
          ) : (
            <textarea
              ref={inputRef}
              autoFocus
              rows={1}
              value={text}
              onChange={(e) => setText(e.target.value)}
              onKeyDown={onKeyDown}
              maxLength={LIMITS.contentMax}
              disabled={busy || exhausted}
              placeholder={busy ? 'AI відповідає…' : exhausted ? 'Ліміт вичерпано' : 'Напишіть повідомлення…'}
              aria-label="Повідомлення"
              className="max-h-[200px] min-w-0 flex-1 resize-none bg-transparent py-2 text-[15px] leading-6 text-slate-900 outline-none placeholder:text-slate-400 disabled:cursor-not-allowed"
            />
          )}
          {recordingSupported() && (
            <button
              type="button"
              onClick={toggleRecording}
              disabled={busy || micDisabled || (exhausted && !recorder.recording)}
              title={micDisabled ? 'У режимі розмови мікрофон слухає сам' : undefined}
              aria-pressed={recorder.recording}
              aria-label={recorder.recording ? 'Зупинити запис і надіслати' : 'Записати голосове повідомлення'}
              className={`flex size-10 shrink-0 items-center justify-center rounded-xl transition focus-visible:ring-4 focus-visible:outline-none disabled:cursor-not-allowed disabled:text-slate-300 ${
                recorder.recording
                  ? 'bg-rose-500 text-white shadow-md shadow-rose-500/30 hover:bg-rose-600 focus-visible:ring-rose-200'
                  : 'text-slate-500 hover:bg-slate-200/70 hover:text-slate-700 focus-visible:ring-indigo-200'
              }`}
            >
              {recorder.recording ? <StopIcon className="size-5" /> : <MicIcon className="size-5" />}
            </button>
          )}
          <button
            type="submit"
            disabled={busy || exhausted || recorder.recording || !text.trim()}
            aria-label="Надіслати"
            className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-600 to-fuchsia-600 text-white shadow-md shadow-indigo-500/25 transition hover:brightness-110 focus-visible:ring-4 focus-visible:ring-indigo-200 focus-visible:outline-none disabled:from-slate-300 disabled:to-slate-300 disabled:shadow-none"
          >
            {busy ? <SpinnerIcon className="size-5 animate-spin" /> : <SendIcon className="size-5" />}
          </button>
        </div>
        {/* Завжди на видноті: людина має знати, що говорить з AI. */}
        <p className="mt-1.5 text-center text-[11px] text-slate-500">
          Це AI, він може помилятися. Не діліться{' '}
          <a href="/privacy" target="_blank" rel="noreferrer" className="underline underline-offset-2 hover:text-slate-700">
            чутливими даними
          </a>
          .
        </p>
        <p className="mt-0.5 flex justify-center gap-3 text-center text-[11px] text-slate-400">
          {left !== null && !exhausted && (
            <span className={left <= 5 ? 'font-medium text-amber-700' : undefined}>
              Сьогодні ще {left} з {quota!.limit} повідомлень
            </span>
          )}
          <span className="hidden sm:inline">Enter — надіслати, Shift+Enter — новий рядок</span>
        </p>
      </div>
    </form>
  )
}

export function EmptyChat({ hasRooms }: { hasRooms: boolean }) {
  return (
    <div className="relative flex flex-1 flex-col items-center justify-center overflow-hidden px-6 text-center">
      <div aria-hidden className="pointer-events-none absolute -top-32 -right-32 size-96 rounded-full bg-fuchsia-200/40 blur-3xl" />
      <div aria-hidden className="pointer-events-none absolute -bottom-40 -left-24 size-96 rounded-full bg-indigo-200/50 blur-3xl" />
      <div className="relative">
        <div className="mx-auto mb-5 flex size-16 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-600 via-violet-600 to-fuchsia-500 text-white shadow-xl shadow-indigo-500/25">
          <ChatIcon className="size-8" />
        </div>
        <h2 className="text-2xl font-semibold tracking-tight text-slate-900">
          {hasRooms ? 'Оберіть чат' : 'Почнімо першу розмову'}
        </h2>
        <p className="mt-2 max-w-sm text-slate-500">
          {hasRooms
            ? 'Виберіть чат ліворуч або створіть новий на будь-яку тему.'
            : 'Натисніть «Новий чат» ліворуч, дайте йому тему, і можна писати.'}
        </p>
      </div>
    </div>
  )
}
