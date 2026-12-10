import { useEffect, useState } from 'react'
import { LogoIcon } from '../../components/icons'
import { clearToken } from '../../lib/auth'
import { navigate } from '../../lib/router'
import { useVisualViewport } from '../../lib/useVisualViewport'
import { getMe, logout, type User } from '../auth/api'
import { errorText, listRooms, type Room } from './api'
import { ChatPanel, EmptyChat } from './ChatPanel'
import { Sidebar } from './Sidebar'
import { WelcomeToast } from './WelcomeToast'

// Дашборд: ліворуч список чатів, праворуч вибраний чат.
export function Dashboard({ roomId }: { roomId: number | null }) {
  const [user, setUser] = useState<User | null>(null)
  const [rooms, setRooms] = useState<Room[] | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)
  useVisualViewport()

  useEffect(() => {
    let cancelled = false
    Promise.all([getMe(), listRooms()])
      .then(([me, list]) => {
        if (cancelled) return
        setUser(me)
        setRooms(list)
        setLoadError(null)
      })
      // 401 сюди теж потрапить, але токен уже стерто, і App перекине на вхід.
      .catch((err) => !cancelled && setLoadError(errorText(err)))
    return () => {
      cancelled = true
    }
  }, [attempt])

  async function onLogout() {
    try {
      await logout()
    } catch {
      // Навіть якщо сервер недоступний, локально виходимо.
    }
    clearToken()
    navigate('/login', { replace: true })
  }

  function onRoomCreated(room: Room) {
    setRooms((list) => [room, ...(list ?? [])])
    navigate(`/chats/${room.id}`)
  }

  if (!user || !rooms) {
    return (
      <div className="flex h-full flex-col items-center justify-center gap-4 px-6 text-center">
        <LogoIcon className={`size-12 ${loadError ? '' : 'animate-pulse'}`} />
        {loadError ? (
          <>
            <p className="max-w-sm text-slate-600">{loadError}</p>
            <button
              type="button"
              onClick={() => setAttempt((n) => n + 1)}
              className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50"
            >
              Спробувати ще раз
            </button>
          </>
        ) : (
          <p className="text-sm text-slate-400">Завантажуємо ваші чати…</p>
        )}
      </div>
    )
  }

  return (
    // Екран закріплено по видимій області (див. useVisualViewport): сторінка не прокручується,
    // скролиться лише стрічка повідомлень, тож шапка з «Режимом розмови» завжди на місці.
    <div className="fixed inset-x-0 top-[var(--app-top,0px)] flex h-[var(--app-height,100dvh)] overflow-hidden">
      <WelcomeToast />
      <Sidebar
        user={user}
        rooms={rooms}
        activeRoomId={roomId}
        onRoomCreated={onRoomCreated}
        onLogout={onLogout}
        className={roomId ? 'hidden md:flex' : 'flex'}
      />
      <main className={`relative min-w-0 flex-1 flex-col ${roomId ? 'flex' : 'hidden md:flex'}`}>
        {roomId ? <ChatPanel key={roomId} roomId={roomId} /> : <EmptyChat hasRooms={rooms.length > 0} />}
      </main>
    </div>
  )
}
