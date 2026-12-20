import { useState, type FormEvent } from 'react'
import { BookIcon, CardsIcon, ChartIcon, ChatIcon, CloseIcon, CrownIcon, LogoIcon, LogoutIcon, PlusIcon, SettingsIcon, SpinnerIcon, UsersIcon } from '../../components/icons'
import { Link } from '../../components/Link'
import type { User } from '../auth/api'
import { createRoom, errorText, LIMITS, type Room } from './api'

type Props = {
  user: User
  rooms: Room[]
  activeRoomId: number | null
  vocabularyActive: boolean
  cardsActive: boolean
  profileActive: boolean
  plansActive: boolean
  statsActive: boolean
  companionsActive: boolean
  dueCount: number | null
  onRoomCreated: (room: Room) => void
  onLogout: () => void
  className?: string
}

const dateFormat = new Intl.DateTimeFormat('uk-UA', { day: 'numeric', month: 'short' })

export function Sidebar({
  user,
  rooms,
  activeRoomId,
  vocabularyActive,
  cardsActive,
  profileActive,
  plansActive,
  statsActive,
  companionsActive,
  dueCount,
  onRoomCreated,
  onLogout,
  className = '',
}: Props) {
  const [creating, setCreating] = useState(false)
  const [loggingOut, setLoggingOut] = useState(false)

  return (
    <aside className={`w-full shrink-0 flex-col border-r border-slate-200/80 bg-white md:w-80 ${className}`}>
      <div className="flex items-center gap-2.5 px-5 pt-5 pb-4">
        <LogoIcon className="size-9" />
        <span className="text-[17px] font-semibold tracking-tight">Language Instructor</span>
      </div>

      <div className="px-4 pb-3">
        {creating ? (
          <NewRoomForm
            onCancel={() => setCreating(false)}
            onCreated={(room) => {
              setCreating(false)
              onRoomCreated(room)
            }}
          />
        ) : (
          <button
            type="button"
            onClick={() => setCreating(true)}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-indigo-600 via-violet-600 to-fuchsia-600 px-4 py-2.5 text-sm font-semibold text-white shadow-md shadow-indigo-500/20 transition hover:brightness-110 focus-visible:ring-4 focus-visible:ring-indigo-200 focus-visible:outline-none active:scale-[0.99]"
          >
            <PlusIcon className="size-5" />
            Новий чат
          </button>
        )}
      </div>

      <div className="px-3 pb-1">
        <Link
          href="/companions"
          aria-current={companionsActive ? 'page' : undefined}
          className={`group flex items-center gap-3 rounded-xl px-2.5 py-2.5 transition ${
            companionsActive ? 'bg-indigo-50 text-indigo-900' : 'text-slate-700 hover:bg-slate-50'
          }`}
        >
          <span
            className={`flex size-9 shrink-0 items-center justify-center rounded-lg ${
              companionsActive ? 'bg-white text-indigo-600 shadow-sm' : 'bg-fuchsia-50 text-fuchsia-600 group-hover:bg-white'
            }`}
          >
            <UsersIcon className="size-[18px]" />
          </span>
          <span className="text-sm font-medium">Персонажі</span>
        </Link>
        <Link
          href="/vocabulary"
          aria-current={vocabularyActive ? 'page' : undefined}
          className={`group flex items-center gap-3 rounded-xl px-2.5 py-2.5 transition ${
            vocabularyActive ? 'bg-indigo-50 text-indigo-900' : 'text-slate-700 hover:bg-slate-50'
          }`}
        >
          <span
            className={`flex size-9 shrink-0 items-center justify-center rounded-lg ${
              vocabularyActive ? 'bg-white text-indigo-600 shadow-sm' : 'bg-amber-50 text-amber-600 group-hover:bg-white'
            }`}
          >
            <BookIcon className="size-[18px]" />
          </span>
          <span className="text-sm font-medium">Словник</span>
        </Link>
        <Link
          href="/cards"
          aria-current={cardsActive ? 'page' : undefined}
          className={`group flex items-center gap-3 rounded-xl px-2.5 py-2.5 transition ${
            cardsActive ? 'bg-indigo-50 text-indigo-900' : 'text-slate-700 hover:bg-slate-50'
          }`}
        >
          <span
            className={`flex size-9 shrink-0 items-center justify-center rounded-lg ${
              cardsActive ? 'bg-white text-indigo-600 shadow-sm' : 'bg-emerald-50 text-emerald-600 group-hover:bg-white'
            }`}
          >
            <CardsIcon className="size-[18px]" />
          </span>
          <span className="flex-1 text-sm font-medium">Картки</span>
          {!!dueCount && (
            <span className="rounded-full bg-emerald-600 px-2 py-0.5 text-xs font-semibold text-white">
              {dueCount >= 100 ? '99+' : dueCount}
            </span>
          )}
        </Link>
        <Link
          href="/plans"
          aria-current={plansActive ? 'page' : undefined}
          className={`group flex items-center gap-3 rounded-xl px-2.5 py-2.5 transition ${
            plansActive ? 'bg-indigo-50 text-indigo-900' : 'text-slate-700 hover:bg-slate-50'
          }`}
        >
          <span
            className={`flex size-9 shrink-0 items-center justify-center rounded-lg ${
              plansActive ? 'bg-white text-indigo-600 shadow-sm' : 'bg-violet-50 text-violet-600 group-hover:bg-white'
            }`}
          >
            <CrownIcon className="size-[18px]" />
          </span>
          <span className="text-sm font-medium">Тарифи</span>
        </Link>
        <Link
          href="/stats"
          aria-current={statsActive ? 'page' : undefined}
          className={`group flex items-center gap-3 rounded-xl px-2.5 py-2.5 transition ${
            statsActive ? 'bg-indigo-50 text-indigo-900' : 'text-slate-700 hover:bg-slate-50'
          }`}
        >
          <span
            className={`flex size-9 shrink-0 items-center justify-center rounded-lg ${
              statsActive ? 'bg-white text-indigo-600 shadow-sm' : 'bg-sky-50 text-sky-600 group-hover:bg-white'
            }`}
          >
            <ChartIcon className="size-[18px]" />
          </span>
          <span className="text-sm font-medium">Статистика</span>
        </Link>
      </div>

      <nav className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-3 pb-3" aria-label="Чати">
        <p className="px-2 pt-2 pb-1.5 text-xs font-medium tracking-wide text-slate-400 uppercase">Ваші чати</p>
        {rooms.length === 0 ? (
          <p className="px-2 py-3 text-sm text-slate-400">Поки що порожньо. Створіть перший чат.</p>
        ) : (
          <ul className="space-y-0.5">
            {rooms.map((room) => {
              const active = room.id === activeRoomId
              return (
                <li key={room.id}>
                  <Link
                    href={`/chats/${room.id}`}
                    aria-current={active ? 'page' : undefined}
                    className={`group flex items-center gap-3 rounded-xl px-2.5 py-2.5 transition ${
                      active ? 'bg-indigo-50 text-indigo-900' : 'text-slate-700 hover:bg-slate-50'
                    }`}
                  >
                    <span
                      className={`flex size-9 shrink-0 items-center justify-center rounded-lg ${
                        active ? 'bg-white text-indigo-600 shadow-sm' : 'bg-slate-100 text-slate-500 group-hover:bg-white'
                      }`}
                    >
                      <ChatIcon className="size-[18px]" />
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm font-medium">{room.title}</span>
                      <span className="block text-xs text-slate-400">{dateFormat.format(new Date(room.created_at))}</span>
                    </span>
                  </Link>
                </li>
              )
            })}
          </ul>
        )}
      </nav>

      <div className="flex items-center gap-2 border-t border-slate-100 px-3 py-2.5">
        {/* Ім'я й аватар ведуть у профіль (мови й рівень) */}
        <Link
          href="/profile"
          aria-current={profileActive ? 'page' : undefined}
          title="Профіль: мови й рівень"
          className={`flex min-w-0 flex-1 items-center gap-3 rounded-xl px-1.5 py-1.5 transition ${
            profileActive ? 'bg-indigo-50' : 'hover:bg-slate-50'
          }`}
        >
          <div className="flex size-9 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-indigo-500 to-fuchsia-500 text-sm font-semibold text-white">
            {user.name.trim().charAt(0).toUpperCase()}
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium text-slate-800">{user.name}</p>
            <p className="truncate text-xs text-slate-400">{user.email}</p>
          </div>
          <SettingsIcon className={`size-5 shrink-0 ${profileActive ? 'text-indigo-600' : 'text-slate-400'}`} />
        </Link>
        <button
          type="button"
          disabled={loggingOut}
          onClick={() => {
            setLoggingOut(true)
            onLogout()
          }}
          title="Вийти"
          aria-label="Вийти"
          className="rounded-lg p-2 text-slate-400 transition hover:bg-rose-50 hover:text-rose-600 focus-visible:ring-2 focus-visible:ring-rose-200 focus-visible:outline-none disabled:opacity-50"
        >
          {loggingOut ? <SpinnerIcon className="size-5 animate-spin" /> : <LogoutIcon className="size-5" />}
        </button>
      </div>
    </aside>
  )
}

function NewRoomForm({ onCancel, onCreated }: { onCancel: () => void; onCreated: (room: Room) => void }) {
  const [title, setTitle] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    const value = title.trim()
    if (!value) return setError('Введіть назву чату')
    setSubmitting(true)
    setError(null)
    try {
      onCreated(await createRoom(value))
    } catch (err) {
      setError(errorText(err))
      setSubmitting(false)
    }
  }

  return (
    <form onSubmit={onSubmit} className="animate-fade-up rounded-xl border border-indigo-100 bg-indigo-50/50 p-2.5">
      <div className="flex items-center gap-1.5">
        <input
          autoFocus
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          onKeyDown={(e) => e.key === 'Escape' && onCancel()}
          maxLength={LIMITS.titleMax}
          disabled={submitting}
          placeholder="Тема, напр. Travel plans"
          aria-label="Назва чату"
          className="min-w-0 flex-1 rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm outline-none placeholder:text-slate-400 focus:border-indigo-400 focus:ring-4 focus:ring-indigo-100"
        />
        <button
          type="button"
          onClick={onCancel}
          aria-label="Скасувати"
          className="rounded-lg p-2 text-slate-400 transition hover:bg-white hover:text-slate-600"
        >
          <CloseIcon className="size-4" />
        </button>
      </div>
      {error && <p className="mt-1.5 px-1 text-xs text-rose-600">{error}</p>}
      <button
        type="submit"
        disabled={submitting}
        className="mt-2 flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 px-3 py-2 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:cursor-wait disabled:opacity-80"
      >
        {submitting && <SpinnerIcon className="size-4 animate-spin" />}
        Створити
      </button>
    </form>
  )
}
