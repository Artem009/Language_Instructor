import type { ReactNode } from 'react'
import { BetaBanner } from '../../components/BetaBanner'
import { LogoIcon } from '../../components/icons'
import { LegalLinks } from '../legal/LegalLinks'

// Двоколонковий макет: ліворуч бренд-панель (на десктопі), праворуч форма.
export function AuthLayout({ title, subtitle, children }: { title: string; subtitle: string; children: ReactNode }) {
  return (
    <div className="flex min-h-full flex-col">
      <BetaBanner />
      <div className="flex flex-1">
        <BrandPanel />

        <main className="relative flex flex-1 items-center justify-center overflow-hidden px-5 py-10 sm:px-8">
          {/* М'які кольорові плями на фоні */}
          <div aria-hidden className="pointer-events-none absolute -top-32 -right-32 size-96 rounded-full bg-fuchsia-200/40 blur-3xl" />
          <div aria-hidden className="pointer-events-none absolute -bottom-40 -left-24 size-96 rounded-full bg-indigo-200/50 blur-3xl" />

          <div className="relative w-full max-w-md">
            <div className="mb-8 flex items-center gap-2.5 lg:hidden">
              <LogoIcon className="size-9" />
              <span className="text-lg font-semibold tracking-tight">Language Instructor</span>
            </div>

            <div className="rounded-3xl border border-white/60 bg-white/70 p-7 shadow-xl shadow-slate-900/5 backdrop-blur-xl sm:p-9">
              <h1 className="text-[28px] leading-tight font-semibold tracking-tight text-slate-900">{title}</h1>
              <p className="mt-2 mb-7 text-slate-500">{subtitle}</p>
              {children}
            </div>

            <LegalLinks className="mt-6 justify-center text-xs" />
          </div>
        </main>
      </div>
    </div>
  )
}

function BrandPanel() {
  return (
    <aside className="relative hidden w-[46%] max-w-2xl flex-col justify-between overflow-hidden bg-gradient-to-br from-indigo-600 via-violet-600 to-fuchsia-500 p-12 text-white lg:flex">
      <div aria-hidden className="absolute -top-24 -left-24 size-80 rounded-full bg-white/10 blur-2xl" />
      <div aria-hidden className="absolute right-[-6rem] bottom-[-6rem] size-[28rem] rounded-full bg-fuchsia-300/30 blur-3xl" />
      <div
        aria-hidden
        className="absolute inset-0 opacity-[0.07] [background-image:radial-gradient(white_1px,transparent_1px)] [background-size:22px_22px]"
      />

      <div className="relative flex items-center gap-2.5">
        <LogoIcon className="size-10 rounded-[11px] ring-1 ring-white/30" />
        <span className="text-lg font-semibold tracking-tight">Language Instructor</span>
      </div>

      <div className="relative">
        <h2 className="max-w-md text-4xl leading-tight font-semibold tracking-tight">
          Говоріть новою мовою щодня. Без страху помилитися.
        </h2>
        <p className="mt-4 max-w-md text-lg text-white/80">
          Ваш AI-співрозмовник підтримає розмову на будь-яку тему, а нові слова одразу потраплять у ваш словник.
        </p>

        <div className="animate-float mt-10 max-w-sm space-y-3">
          <Bubble side="left">Hey! How was your weekend? 🌿</Bubble>
          <Bubble side="right">
            It was great, I <mark className="rounded bg-amber-200/90 px-1 text-indigo-950">hiked</mark> in the mountains!
          </Bubble>
          <Bubble side="left">Sounds amazing! Which trail did you take?</Bubble>
        </div>
      </div>

      <ul className="relative flex flex-wrap gap-2 text-sm">
        {['Розмови на ваші теми', 'Особистий словник', 'Картки з повтореннями'].map((f) => (
          <li key={f} className="rounded-full bg-white/15 px-3.5 py-1.5 ring-1 ring-white/20 backdrop-blur">
            {f}
          </li>
        ))}
      </ul>
    </aside>
  )
}

function Bubble({ side, children }: { side: 'left' | 'right'; children: ReactNode }) {
  return side === 'left' ? (
    <div className="w-fit max-w-[85%] rounded-2xl rounded-bl-md bg-white/95 px-4 py-2.5 text-[15px] text-slate-800 shadow-lg shadow-indigo-900/20">
      {children}
    </div>
  ) : (
    <div className="ml-auto w-fit max-w-[85%] rounded-2xl rounded-br-md bg-indigo-950/40 px-4 py-2.5 text-[15px] text-white shadow-lg ring-1 ring-white/20 backdrop-blur">
      {children}
    </div>
  )
}
