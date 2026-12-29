import { useEffect, useState } from 'react'
import { CloseIcon, SparklesIcon } from '../../components/icons'
import { consumeWelcome, peekWelcome } from '../../lib/auth'
import { languageObject } from '../../lib/languageName'

// Вітальний тост зверху: з'являється один раз одразу після реєстрації, закривається хрестиком.
export function WelcomeToast({ targetLanguage }: { targetLanguage: string }) {
  const [name, setName] = useState(peekWelcome)

  // Прапорець стираємо одразу: після перезавантаження сторінки тост уже не з'явиться.
  useEffect(() => consumeWelcome(), [])

  if (!name) return null

  return (
    <div className="pointer-events-none fixed inset-x-0 top-4 z-50 flex justify-center px-4">
      <div
        role="status"
        className="animate-toast-in pointer-events-auto flex w-full max-w-md items-start gap-3 rounded-2xl bg-gradient-to-r from-indigo-600 via-violet-600 to-fuchsia-500 p-4 pr-3 text-white shadow-2xl shadow-indigo-900/30 ring-1 ring-white/20"
      >
        <div className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-white/15 ring-1 ring-white/25">
          <SparklesIcon className="size-5" />
        </div>
        <div className="min-w-0 flex-1 pt-0.5">
          <p className="font-semibold">Вітаємо, {name}! 🎉</p>
          <p className="mt-0.5 text-sm text-white/85">Акаунт створено. Почніть перший чат і практикуйте {languageObject(targetLanguage)}.</p>
        </div>
        <button
          type="button"
          onClick={() => setName(null)}
          aria-label="Закрити"
          className="rounded-lg p-1.5 text-white/80 transition hover:bg-white/15 hover:text-white focus-visible:ring-2 focus-visible:ring-white/60 focus-visible:outline-none"
        >
          <CloseIcon className="size-5" />
        </button>
      </div>
    </div>
  )
}
