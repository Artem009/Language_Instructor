import { useState } from 'react'
import { CloseIcon } from './icons'

// Плашку закрито: на цьому пристрої більше не показуємо (і після виходу з акаунта).
const KEY = 'li:beta-banner-closed'

// Тонка смужка зверху: застосунок ще розвивається. На вході, у реєстрації й у списку чатів.
export function BetaBanner() {
  const [closed, setClosed] = useState(() => localStorage.getItem(KEY) === '1')
  if (closed) return null

  function close() {
    localStorage.setItem(KEY, '1')
    setClosed(true)
  }

  return (
    <aside
      aria-label="Бета-версія"
      className="relative z-10 flex shrink-0 items-center gap-2 border-b border-amber-200 bg-amber-50 py-1 pr-1.5 pl-4 text-[13px] leading-snug text-amber-900"
    >
      <p className="min-w-0 flex-1 py-1 sm:text-center">
        <span className="font-semibold">Бета-версія:</span> застосунок ще розвивається, можливі помилки та зміни
      </p>
      <button
        type="button"
        onClick={close}
        aria-label="Закрити повідомлення про бета-версію"
        className="shrink-0 rounded-lg p-2 text-amber-700 transition hover:bg-amber-100 hover:text-amber-900 focus-visible:ring-2 focus-visible:ring-amber-400 focus-visible:outline-none"
      >
        <CloseIcon className="size-4" />
      </button>
    </aside>
  )
}
