import { useCallback, useEffect, useState } from 'react'
import { BetaBanner } from '../../components/BetaBanner'
import { LogoIcon } from '../../components/icons'
import { clearToken } from '../../lib/auth'
import { navigate } from '../../lib/router'
import { useVisualViewport } from '../../lib/useVisualViewport'
import { getMe, logout, type User } from '../auth/api'
import { getConsents, type ConsentsStatus } from '../consents/api'
import { ConsentGate } from '../consents/ConsentGate'
import { errorText, listRooms, type Room } from './api'
import { CARDS_COUNT_MAX, getCards } from '../vocabulary/api'
import { CardsPage } from '../vocabulary/CardsPage'
import { CompanionsPage } from '../companions/CompanionsPage'
import { PlansPage } from '../plans/PlansPage'
import { ProfilePage } from '../profile/ProfilePage'
import { StatsPage } from '../stats/StatsPage'
import { VocabularyPage } from '../vocabulary/VocabularyPage'
import { ChatPanel, EmptyChat } from './ChatPanel'
import { Sidebar } from './Sidebar'
import { WelcomeToast } from './WelcomeToast'

// Що показуємо праворуч: нічого (вибір чату), чат, словник, картки, профіль, тарифи, статистика або персонажі.
export type DashboardView =
  | { kind: 'home' }
  | { kind: 'chat'; roomId: number }
  | { kind: 'vocabulary' }
  | { kind: 'cards' }
  | { kind: 'profile' }
  | { kind: 'plans' }
  | { kind: 'stats' }
  | { kind: 'companions' }

// Дашборд: ліворуч список чатів, праворуч вибраний чат або словник.
export function Dashboard({ view }: { view: DashboardView }) {
  const roomId = view.kind === 'chat' ? view.roomId : null
  // На телефоні видно або список (sidebar), або сторінку праворуч.
  const showMain = view.kind !== 'home'
  const [user, setUser] = useState<User | null>(null)
  const [rooms, setRooms] = useState<Room[] | null>(null)
  const [consents, setConsents] = useState<ConsentsStatus | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)
  // Скільки карток чекає на повторення (лічильник у бічній панелі). null = ще не знаємо.
  const [dueCount, setDueCount] = useState<number | null>(null)
  useVisualViewport()

  const refreshDue = useCallback(() => {
    getCards(CARDS_COUNT_MAX)
      .then((cards) => setDueCount(cards.length))
      .catch(() => {})
  }, [])

  // Оновлюємо при переході між сторінками (могли додати слово або повторити картки).
  useEffect(() => {
    refreshDue()
  }, [view.kind, refreshDue])

  useEffect(() => {
    let cancelled = false
    Promise.all([getMe(), listRooms(), getConsents()])
      .then(([me, list, status]) => {
        if (cancelled) return
        setUser(me)
        setRooms(list)
        setConsents(status)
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

  function onRoomDeleted(id: number) {
    setRooms((list) => list?.filter((r) => r.id !== id) ?? null)
    if (id === roomId) navigate('/', { replace: true })
  }

  if (!user || !rooms || !consents) {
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

  // Без чинних згод застосунок не показуємо: їх просимо перед усім іншим.
  if (!consents.complete) {
    return (
      <ConsentGate
        status={consents}
        email={user.email}
        onAccepted={() => setConsents({ ...consents, complete: true })}
        onLogout={onLogout}
      />
    )
  }

  return (
    // Екран закріплено по видимій області (див. useVisualViewport): сторінка не прокручується,
    // скролиться лише стрічка повідомлень, тож шапка з «Режимом розмови» завжди на місці.
    <div className="fixed inset-x-0 top-[var(--app-top,0px)] flex h-[var(--app-height,100dvh)] flex-col overflow-hidden">
      <WelcomeToast targetLanguage={user.target_language} />
      {/* Лише у списку чатів: у самому чаті місце потрібне для розмови. */}
      {view.kind === 'home' && <BetaBanner />}
      <div className="flex min-h-0 flex-1">
        <Sidebar
          user={user}
          rooms={rooms}
          activeRoomId={roomId}
          vocabularyActive={view.kind === 'vocabulary'}
          cardsActive={view.kind === 'cards'}
          profileActive={view.kind === 'profile'}
          plansActive={view.kind === 'plans'}
          statsActive={view.kind === 'stats'}
          companionsActive={view.kind === 'companions'}
          dueCount={dueCount}
          onRoomCreated={onRoomCreated}
          onRoomDeleted={onRoomDeleted}
          onLogout={onLogout}
          className={showMain ? 'hidden md:flex' : 'flex'}
        />
        <main className={`relative min-w-0 flex-1 flex-col ${showMain ? 'flex' : 'hidden md:flex'}`}>
          {view.kind === 'chat' ? (
            <ChatPanel key={view.roomId} roomId={view.roomId} targetLanguage={user.target_language} />
          ) : view.kind === 'vocabulary' ? (
            <VocabularyPage />
          ) : view.kind === 'cards' ? (
            <CardsPage onReviewed={refreshDue} />
          ) : view.kind === 'profile' ? (
            <ProfilePage user={user} onSaved={setUser} />
          ) : view.kind === 'plans' ? (
            <PlansPage />
          ) : view.kind === 'stats' ? (
            <StatsPage />
          ) : view.kind === 'companions' ? (
            <CompanionsPage />
          ) : (
            <EmptyChat hasRooms={rooms.length > 0} />
          )}
        </main>
      </div>
    </div>
  )
}
