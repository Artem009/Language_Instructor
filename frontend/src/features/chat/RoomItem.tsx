import { useState } from 'react'
import { AlertIcon, ChatIcon, SpinnerIcon, TrashIcon } from '../../components/icons'
import { Link } from '../../components/Link'
import { deleteRoom, errorText, type Room } from './api'

const dateFormat = new Intl.DateTimeFormat('uk-UA', { day: 'numeric', month: 'short' })

// Чат у бічній панелі: посилання і кнопка видалення з підтвердженням на місці.
export function RoomItem({ room, active, onDeleted }: { room: Room; active: boolean; onDeleted: () => void }) {
  const [confirming, setConfirming] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function remove() {
    setDeleting(true)
    setError(null)
    try {
      await deleteRoom(room.id)
    } catch (err) {
      setError(errorText(err))
      setDeleting(false)
      return
    }
    onDeleted()
  }

  if (confirming) {
    return (
      <li className="rounded-xl bg-rose-50 px-3 py-2.5 text-sm text-rose-800">
        <p className="font-medium break-words">Видалити «{room.title}»?</p>
        <p className="mt-0.5 text-xs">Усі повідомлення зникнуть назавжди. Слова у словнику залишаться.</p>
        {error && (
          <p role="alert" className="mt-1.5 flex items-center gap-1.5 text-xs">
            <AlertIcon className="size-4 shrink-0" /> {error}
          </p>
        )}
        <div className="mt-2 flex items-center gap-1.5">
          <button
            type="button"
            onClick={remove}
            disabled={deleting}
            className="flex items-center gap-1.5 rounded-lg bg-rose-600 px-3 py-1.5 font-semibold text-white transition hover:bg-rose-700 disabled:opacity-60"
          >
            {deleting && <SpinnerIcon className="size-4 animate-spin" />}
            Видалити
          </button>
          <button
            type="button"
            autoFocus
            onClick={() => {
              setConfirming(false)
              setError(null)
            }}
            disabled={deleting}
            className="rounded-lg px-3 py-1.5 font-medium transition hover:bg-rose-100 disabled:opacity-60"
          >
            Скасувати
          </button>
        </div>
      </li>
    )
  }

  return (
    <li
      className={`group flex items-center rounded-xl transition ${
        active ? 'bg-indigo-50 text-indigo-900' : 'text-slate-700 hover:bg-slate-50'
      }`}
    >
      <Link
        href={`/chats/${room.id}`}
        aria-current={active ? 'page' : undefined}
        className="flex min-w-0 flex-1 items-center gap-3 rounded-xl py-2.5 pl-2.5"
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
      <button
        type="button"
        onClick={() => setConfirming(true)}
        aria-label={`Видалити чат «${room.title}»`}
        title="Видалити чат"
        className="mx-1 shrink-0 rounded-lg p-2 text-slate-400 transition hover:bg-rose-50 hover:text-rose-600 focus-visible:ring-2 focus-visible:ring-rose-200 focus-visible:outline-none"
      >
        <TrashIcon className="size-[18px]" />
      </button>
    </li>
  )
}
