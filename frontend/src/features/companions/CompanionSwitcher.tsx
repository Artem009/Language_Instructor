import { useEffect, useRef, useState } from 'react'
import { CheckIcon, ChevronDownIcon, SpinnerIcon, UsersIcon } from '../../components/icons'
import { Link } from '../../components/Link'
import { activateCompanion, companionErrorText, GENDER_LABELS, listCompanions, type Companion } from './api'
import { CompanionAvatar } from './CompanionAvatar'

// Кнопка в шапці чату: хто зараз відповідає (активний персонаж) і швидке перемикання.
// Активний персонаж один на всі чати, тож перемикання діє з наступної відповіді в будь-якому чаті.
export function CompanionSwitcher() {
  const [companions, setCompanions] = useState<Companion[] | null>(null)
  const [open, setOpen] = useState(false)
  const [switchingId, setSwitchingId] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)
  const rootRef = useRef<HTMLDivElement>(null)
  const active = companions?.find((c) => c.is_active) ?? null

  // Список беремо при появі шапки і щоразу, як відкривають меню (могли змінити на сторінці «Персонажі»).
  useEffect(() => {
    let cancelled = false
    listCompanions()
      .then((list) => !cancelled && setCompanions(list))
      .catch((err) => !cancelled && setError(companionErrorText(err)))
    return () => {
      cancelled = true
    }
  }, [open])

  // Закриваємо по кліку поза меню та по Escape.
  useEffect(() => {
    if (!open) return
    const onPointer = (e: PointerEvent) => {
      if (!rootRef.current?.contains(e.target as Node)) setOpen(false)
    }
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpen(false)
    }
    document.addEventListener('pointerdown', onPointer)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('pointerdown', onPointer)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  async function choose(c: Companion) {
    if (c.is_active) return setOpen(false)
    setSwitchingId(c.id)
    setError(null)
    try {
      const updated = await activateCompanion(c.id)
      setCompanions((list) => list?.map((x) => ({ ...x, is_active: x.id === updated.id })) ?? list)
      setOpen(false)
    } catch (err) {
      setError(companionErrorText(err))
    } finally {
      setSwitchingId(null)
    }
  }

  return (
    <div ref={rootRef} className="relative shrink-0">
      <button
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label={active ? `Співрозмовник: ${active.name}` : 'Співрозмовник'}
        title="Хто відповідає в чатах"
        onClick={() => {
          setOpen((v) => !v)
          setError(null)
        }}
        className="flex items-center gap-1.5 rounded-full p-0.5 text-sm font-medium text-slate-700 transition hover:bg-slate-50 focus-visible:ring-4 focus-visible:ring-indigo-200 focus-visible:outline-none sm:rounded-xl sm:border sm:border-slate-200 sm:bg-white sm:py-1.5 sm:pr-2.5 sm:pl-1.5"
      >
        {active ? (
          // На телефоні лише аватар без рамки: шапка чату й так тісна.
          <CompanionAvatar name={active.name} gender={active.gender} size="size-8 text-sm sm:size-7 sm:text-xs" />
        ) : (
          <span className="flex size-7 items-center justify-center rounded-full bg-slate-100 text-slate-500">
            <UsersIcon className="size-4" />
          </span>
        )}
        <span className="hidden max-w-28 truncate sm:inline">{active?.name ?? '…'}</span>
        <ChevronDownIcon className="hidden size-4 text-slate-400 sm:block" />
      </button>
      {open && (
        <div
          role="menu"
          aria-label="Співрозмовник"
          // На телефоні меню на всю ширину під шапкою, як «Слова».
          className="fixed inset-x-3 top-16 z-30 overflow-hidden rounded-2xl border border-slate-200 bg-white p-1.5 shadow-xl shadow-slate-900/10 sm:absolute sm:inset-x-auto sm:top-auto sm:right-0 sm:mt-2 sm:w-72"
        >
          <p className="px-3 pt-2 pb-1.5 text-xs font-medium tracking-wide text-slate-400 uppercase">Хто відповідає</p>
          {!companions && !error && (
            <p className="flex items-center gap-2 px-3 py-2.5 text-sm text-slate-500">
              <SpinnerIcon className="size-4 animate-spin" /> Завантажую…
            </p>
          )}
          <div className="max-h-[50vh] overflow-y-auto">
            {companions?.map((c) => (
              <button
                key={c.id}
                type="button"
                role="menuitemradio"
                aria-checked={c.is_active}
                disabled={switchingId !== null}
                onClick={() => choose(c)}
                className={`flex w-full items-center gap-3 rounded-xl px-3 py-2 text-left transition hover:bg-slate-50 disabled:cursor-wait ${
                  c.is_active ? 'bg-indigo-50' : ''
                }`}
              >
                <CompanionAvatar name={c.name} gender={c.gender} size="size-8 text-sm" />
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-sm font-medium text-slate-900">{c.name}</span>
                  <span className="block truncate text-xs text-slate-500">
                    {GENDER_LABELS[c.gender]} · {c.voice}
                  </span>
                </span>
                {switchingId === c.id ? (
                  <SpinnerIcon className="size-4 shrink-0 animate-spin text-indigo-500" />
                ) : (
                  c.is_active && <CheckIcon className="size-4 shrink-0 text-indigo-600" />
                )}
              </button>
            ))}
          </div>
          {error && (
            <p role="alert" className="px-3 pt-1 pb-2 text-xs text-rose-600">
              {error}
            </p>
          )}
          <div className="mt-1 border-t border-slate-100 pt-1">
            <Link
              href="/companions"
              onClick={() => setOpen(false)}
              className="flex items-center gap-2 rounded-xl px-3 py-2.5 text-sm font-medium text-indigo-600 transition hover:bg-indigo-50"
            >
              <UsersIcon className="size-4" /> Керувати персонажами
            </Link>
          </div>
        </div>
      )}
    </div>
  )
}
