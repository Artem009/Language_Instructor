import { useCallback, useEffect, useState } from 'react'
import { AlertIcon, ArrowLeftIcon, CardsIcon, SpinnerIcon } from '../../components/icons'
import { Link } from '../../components/Link'
import { getCards, reviewWord, vocabularyErrorText, type Rating, type VocabularyWord } from './api'

type State =
  | { status: 'loading' }
  | { status: 'error'; text: string }
  | { status: 'ready'; queue: VocabularyWord[] }

const RATINGS: { rating: Rating; label: string; hint: string; className: string }[] = [
  { rating: 1, label: 'Не знаю', hint: '1', className: 'bg-rose-600 text-white hover:bg-rose-700' },
  { rating: 2, label: 'Важко', hint: '2', className: 'bg-amber-500 text-white hover:bg-amber-600' },
  { rating: 3, label: 'Знаю', hint: '3', className: 'bg-emerald-600 text-white hover:bg-emerald-700' },
  { rating: 4, label: 'Легко', hint: '4', className: 'bg-sky-600 text-white hover:bg-sky-700' },
]

// Слова, що повернуться скоро (короткі кроки навчання), рахуємо в межах години.
const SOON_MS = 60 * 60 * 1000

// Вікно карток: слово мовою, яку вивчаєш, -> «Показати переклад» -> 4 оцінки -> наступна картка.
export function CardsPage({ onReviewed }: { onReviewed: () => void }) {
  const [state, setState] = useState<State>({ status: 'loading' })
  const [revealed, setRevealed] = useState(false)
  const [sending, setSending] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [done, setDone] = useState(0)
  // Найближча дата, коли повернеться щойно повторене слово (короткі кроки навчання).
  const [nextReturn, setNextReturn] = useState<number | null>(null)
  const [nextInMin, setNextInMin] = useState<number | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let cancelled = false
    getCards()
      .then((queue) => !cancelled && setState({ status: 'ready', queue }))
      .catch((err) => !cancelled && setState({ status: 'error', text: vocabularyErrorText(err) }))
    return () => {
      cancelled = true
    }
  }, [attempt])

  function reload() {
    setState({ status: 'loading' })
    setRevealed(false)
    setError(null)
    setAttempt((n) => n + 1)
  }

  const card = state.status === 'ready' ? state.queue[0] : undefined

  const rate = useCallback(
    async (rating: Rating) => {
      if (!card || sending) return
      setSending(true)
      setError(null)
      try {
        const updated = await reviewWord(card.id, rating)
        const now = Date.now()
        const due = new Date(updated.due).getTime()
        // Попереднє «скоро» вже настало? Тоді його не враховуємо.
        const soonest = Math.min(nextReturn !== null && nextReturn > now ? nextReturn : Infinity, due)
        const left = soonest - now
        setNextReturn(soonest)
        setNextInMin(left > 0 && left < SOON_MS ? Math.max(1, Math.ceil(left / 60_000)) : null)
        setDone((n) => n + 1)
        setRevealed(false)
        onReviewed()
        // Черга закінчилась: питаємо сервер ще раз (могли настати нові або короткі кроки).
        if (state.status === 'ready' && state.queue.length <= 1) reload()
        else setState((s) => (s.status === 'ready' ? { status: 'ready', queue: s.queue.slice(1) } : s))
      } catch (err) {
        setError(vocabularyErrorText(err))
      } finally {
        setSending(false)
      }
    },
    [card, sending, state, onReviewed, nextReturn],
  )

  // Клавіатура на десктопі: пробіл = показати переклад, 1-4 = оцінка.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (!card || e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return
      if (!revealed && (e.key === ' ' || e.key === 'Enter')) {
        e.preventDefault()
        setRevealed(true)
      } else if (revealed && ['1', '2', '3', '4'].includes(e.key)) {
        void rate(Number(e.key) as Rating)
      }
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [card, revealed, rate])

  return (
    <>
      <header className="flex h-16 shrink-0 items-center gap-2 border-b border-slate-200/80 bg-white/80 px-3 backdrop-blur sm:px-6">
        <Link href="/" aria-label="До списку чатів" className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 md:hidden">
          <ArrowLeftIcon className="size-5" />
        </Link>
        <h1 className="flex-1 text-[17px] font-semibold tracking-tight text-slate-900">Картки</h1>
        {state.status === 'ready' && state.queue.length > 0 && (
          <span className="rounded-full bg-indigo-50 px-3 py-1 text-sm font-medium text-indigo-700">
            {state.queue.length === 20 ? '20+' : state.queue.length} залишилось
          </span>
        )}
      </header>

      <div className="flex min-h-0 flex-1 flex-col overflow-y-auto overscroll-contain bg-slate-50 px-4 py-6 sm:px-8">
        <div className="mx-auto flex w-full max-w-md flex-1 flex-col">
          {state.status === 'loading' && (
            <p className="flex items-center justify-center gap-2 py-16 text-slate-500">
              <SpinnerIcon className="size-5 animate-spin" /> Завантажую картки…
            </p>
          )}

          {state.status === 'error' && (
            <div className="py-16 text-center">
              <p className="text-slate-600">{state.text}</p>
              <button
                type="button"
                onClick={reload}
                className="mt-3 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50"
              >
                Спробувати ще раз
              </button>
            </div>
          )}

          {state.status === 'ready' && !card && (
            <div className="flex flex-1 flex-col items-center justify-center py-12 text-center">
              <div className="mb-4 flex size-16 items-center justify-center rounded-2xl bg-gradient-to-br from-emerald-100 to-teal-100 text-emerald-600">
                <CardsIcon className="size-8" />
              </div>
              <p className="text-xl font-semibold text-slate-800">На сьогодні все</p>
              <p className="mt-1 max-w-xs text-slate-500">
                {done > 0 ? `Повторено карток: ${done}. ` : ''}
                {nextInMin
                  ? `Деякі слова повернуться через ${nextInMin} хв.`
                  : 'Нові картки з’являться, коли настане час повторення.'}
              </p>
              <button
                type="button"
                onClick={reload}
                className="mt-5 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50"
              >
                Перевірити ще раз
              </button>
            </div>
          )}

          {card && (
            <div className="flex flex-1 flex-col">
              <div key={card.id} className="animate-fade-up flex flex-1 flex-col items-center justify-center rounded-3xl border border-slate-200 bg-white px-6 py-10 text-center shadow-sm">
                <p className="text-4xl font-semibold tracking-tight break-words text-slate-900 sm:text-5xl">{card.word}</p>
                {revealed ? (
                  <div className="animate-fade-up mt-6 w-full border-t border-slate-100 pt-6">
                    <p className="text-2xl font-medium text-indigo-700">{card.translation}</p>
                    {card.context && <p className="mt-4 text-[15px] leading-relaxed text-slate-500 italic">“{card.context}”</p>}
                  </div>
                ) : (
                  <p className="mt-4 text-sm text-slate-400">Пригадайте переклад</p>
                )}
              </div>

              {error && (
                <p role="alert" className="mt-3 flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">
                  <AlertIcon className="size-4 shrink-0" /> {error}
                </p>
              )}

              <div className="mt-4 pb-[env(safe-area-inset-bottom)]">
                {revealed ? (
                  <div className="grid grid-cols-4 gap-2">
                    {RATINGS.map((r) => (
                      <button
                        key={r.rating}
                        type="button"
                        disabled={sending}
                        onClick={() => rate(r.rating)}
                        className={`flex flex-col items-center rounded-2xl px-1 py-3.5 text-[15px] font-semibold shadow-sm transition active:scale-[0.97] disabled:opacity-60 ${r.className}`}
                      >
                        {r.label}
                        <span className="mt-0.5 hidden text-[11px] font-normal opacity-75 md:block">{r.hint}</span>
                      </button>
                    ))}
                  </div>
                ) : (
                  <button
                    type="button"
                    onClick={() => setRevealed(true)}
                    className="w-full rounded-2xl bg-gradient-to-br from-indigo-600 to-fuchsia-600 px-4 py-4 text-base font-semibold text-white shadow-md shadow-indigo-500/25 transition active:scale-[0.98]"
                  >
                    Показати переклад
                    <span className="ml-2 hidden text-xs font-normal opacity-75 md:inline">пробіл</span>
                  </button>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </>
  )
}
