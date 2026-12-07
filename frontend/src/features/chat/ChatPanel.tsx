import { useEffect, useLayoutEffect, useRef, useState, type FormEvent, type KeyboardEvent } from 'react'
import { AlertIcon, ArrowLeftIcon, ChatIcon, SendIcon, SpinnerIcon } from '../../components/icons'
import { Link } from '../../components/Link'
import { ApiError } from '../../lib/api'
import { errorText, getRoom, LIMITS, listMessages, sendMessage, type Message, type Room } from './api'

const timeFormat = new Intl.DateTimeFormat('uk-UA', { hour: '2-digit', minute: '2-digit' })

type State =
  | { status: 'loading' }
  | { status: 'error'; message: string; notFound?: boolean }
  | { status: 'ready'; room: Room; messages: Message[] }

// Вибраний чат: стрічка повідомлень і поле вводу. Без real-time: нове повідомлення
// додаємо до стрічки після відповіді сервера.
export function ChatPanel({ roomId }: { roomId: number }) {
  const [state, setState] = useState<State>({ status: 'loading' })
  const [attempt, setAttempt] = useState(0)
  const scrollRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    let cancelled = false
    Promise.all([getRoom(roomId), listMessages(roomId)])
      .then(([room, messages]) => !cancelled && setState({ status: 'ready', room, messages }))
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
  // Після завантаження і кожного нового повідомлення прокручуємо донизу.
  useLayoutEffect(() => {
    const el = scrollRef.current
    if (el) el.scrollTop = el.scrollHeight
  }, [messageCount])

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
      <ChatHeader title={room.title} />
      <div ref={scrollRef} className="min-h-0 flex-1 overflow-y-auto bg-slate-50 px-4 py-6 sm:px-8">
        {messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center text-center">
            <div className="mb-4 flex size-14 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-100 to-fuchsia-100 text-indigo-600">
              <ChatIcon className="size-7" />
            </div>
            <p className="font-medium text-slate-700">Тут поки тихо</p>
            <p className="mt-1 max-w-xs text-sm text-slate-500">Напишіть перше повідомлення англійською. Помилятися можна!</p>
          </div>
        ) : (
          <ul className="mx-auto flex max-w-3xl flex-col gap-3">
            {messages.map((m) => (
              <MessageBubble key={m.id} message={m} />
            ))}
          </ul>
        )}
      </div>
      <Composer
        roomId={room.id}
        onSent={(message) =>
          setState((s) => (s.status === 'ready' ? { ...s, messages: [...s.messages, message] } : s))
        }
      />
    </>
  )
}

function ChatHeader({ title }: { title: string }) {
  return (
    <header className="flex h-16 shrink-0 items-center gap-2 border-b border-slate-200/80 bg-white/80 px-3 backdrop-blur sm:px-6">
      <Link
        href="/"
        aria-label="До списку чатів"
        className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 md:hidden"
      >
        <ArrowLeftIcon className="size-5" />
      </Link>
      <h1 className="truncate text-[17px] font-semibold tracking-tight text-slate-900">{title}</h1>
    </header>
  )
}

function MessageBubble({ message }: { message: Message }) {
  const mine = message.role === 'user'
  return (
    <li className={`animate-fade-up flex flex-col ${mine ? 'items-end' : 'items-start'}`}>
      <div
        className={`max-w-[85%] rounded-2xl px-4 py-2.5 text-[15px] leading-relaxed break-words whitespace-pre-wrap shadow-sm sm:max-w-[75%] ${
          mine
            ? 'rounded-br-md bg-gradient-to-br from-indigo-600 to-violet-600 text-white shadow-indigo-500/20'
            : 'rounded-bl-md border border-slate-200 bg-white text-slate-800'
        }`}
      >
        {message.content}
      </div>
      <span className="mt-1 px-1 text-[11px] text-slate-400">{timeFormat.format(new Date(message.created_at))}</span>
    </li>
  )
}

function Composer({ roomId, onSent }: { roomId: number; onSent: (m: Message) => void }) {
  const [text, setText] = useState('')
  const [sending, setSending] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)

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
    if (!content || sending) return
    setSending(true)
    setError(null)
    try {
      onSent(await sendMessage(roomId, content))
      setText('')
    } catch (err) {
      setError(errorText(err))
    } finally {
      setSending(false)
      inputRef.current?.focus()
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
        {error && (
          <p role="alert" className="mb-2 flex items-center gap-1.5 text-sm text-rose-600">
            <AlertIcon className="size-4 shrink-0" />
            {error}
          </p>
        )}
        <div className="flex items-end gap-2 rounded-2xl border border-slate-200 bg-slate-50 p-1.5 pl-4 transition focus-within:border-indigo-300 focus-within:bg-white focus-within:ring-4 focus-within:ring-indigo-100">
          <textarea
            ref={inputRef}
            autoFocus
            rows={1}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={onKeyDown}
            maxLength={LIMITS.contentMax}
            placeholder="Напишіть повідомлення…"
            aria-label="Повідомлення"
            className="max-h-[200px] min-w-0 flex-1 resize-none bg-transparent py-2 text-[15px] leading-6 text-slate-900 outline-none placeholder:text-slate-400"
          />
          <button
            type="submit"
            disabled={sending || !text.trim()}
            aria-label="Надіслати"
            className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-600 to-fuchsia-600 text-white shadow-md shadow-indigo-500/25 transition hover:brightness-110 focus-visible:ring-4 focus-visible:ring-indigo-200 focus-visible:outline-none disabled:from-slate-300 disabled:to-slate-300 disabled:shadow-none"
          >
            {sending ? <SpinnerIcon className="size-5 animate-spin" /> : <SendIcon className="size-5" />}
          </button>
        </div>
        <p className="mt-1.5 hidden text-center text-[11px] text-slate-400 sm:block">Enter — надіслати, Shift+Enter — новий рядок</p>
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
