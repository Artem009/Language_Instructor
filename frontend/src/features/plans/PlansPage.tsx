import { useEffect, useState, type ReactNode } from 'react'
import { AlertIcon, ArrowLeftIcon, BookIcon, ChatIcon, CheckIcon, CrownIcon, SpinnerIcon, WaveIcon } from '../../components/icons'
import { Link } from '../../components/Link'
import { getPlans, getUsage, plansErrorText, type Plan, type Usage } from './api'

type Load = { status: 'loading' } | { status: 'error'; text: string } | { status: 'ready'; plans: Plan[]; usage: Usage }

const timeFormat = new Intl.DateTimeFormat('uk-UA', { hour: '2-digit', minute: '2-digit' })

// Тарифи: поточний план із лімітами й використанням за сьогодні, Pro поки розмитий (недоступний).
export function PlansPage() {
  const [load, setLoad] = useState<Load>({ status: 'loading' })
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let cancelled = false
    Promise.all([getPlans(), getUsage()])
      .then(([plans, usage]) => !cancelled && setLoad({ status: 'ready', plans, usage }))
      .catch((err) => !cancelled && setLoad({ status: 'error', text: plansErrorText(err) }))
    return () => {
      cancelled = true
    }
  }, [attempt])

  return (
    <>
      <header className="flex h-16 shrink-0 items-center gap-2 border-b border-slate-200/80 bg-white/80 px-3 backdrop-blur sm:px-6">
        <Link href="/" aria-label="До списку чатів" className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 md:hidden">
          <ArrowLeftIcon className="size-5" />
        </Link>
        <h1 className="flex-1 text-[17px] font-semibold tracking-tight text-slate-900">Тарифи</h1>
      </header>

      <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain bg-slate-50 px-4 py-6 sm:px-8">
        <div className="mx-auto max-w-3xl">
          {load.status === 'loading' && (
            <p className="flex items-center gap-2 py-6 text-slate-500">
              <SpinnerIcon className="size-5 animate-spin" /> Завантажую тарифи…
            </p>
          )}

          {load.status === 'error' && (
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <p role="alert" className="flex items-center gap-2 text-rose-700">
                <AlertIcon className="size-5 shrink-0" /> {load.text}
              </p>
              <button
                type="button"
                onClick={() => {
                  setLoad({ status: 'loading' })
                  setAttempt((n) => n + 1)
                }}
                className="mt-3 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50"
              >
                Спробувати ще раз
              </button>
            </div>
          )}

          {load.status === 'ready' && <Plans plans={load.plans} usage={load.usage} />}
        </div>
      </div>
    </>
  )
}

function Plans({ plans, usage }: { plans: Plan[]; usage: Usage }) {
  const current = usage.plan
  // Інші плани поки не можна обрати: показуємо їх розмитими.
  const others = plans.filter((p) => p.id !== current.id)
  const resetTime = timeFormat.format(new Date(usage.resets_at))

  return (
    <>
      <p className="mb-5 text-sm text-slate-500">
        Денні ліміти оновлюються щодня о {resetTime}. Слова у словнику не згорають: місце звільняється, коли видаляєте слово.
      </p>
      <div className="grid gap-4 md:grid-cols-2">
        <section className="rounded-2xl border-2 border-indigo-200 bg-white p-5 shadow-sm sm:p-6">
          <div className="flex items-center justify-between gap-3">
            <h2 className="text-xl font-semibold text-slate-900">{current.name}</h2>
            <span className="flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-semibold text-indigo-700">
              <CheckIcon className="size-3.5" /> Ваш тариф
            </span>
          </div>
          <p className="mt-1 text-sm text-slate-500">Сьогодні використано</p>
          <div className="mt-5 space-y-5">
            <Meter
              icon={<ChatIcon className="size-[18px]" />}
              tone="bg-indigo-50 text-indigo-600"
              title="Повідомлення за день"
              hint="Текст і голос з кнопки мікрофона"
              used={usage.messages.used}
              limit={usage.messages.limit}
              format={(n) => String(n)}
            />
            <Meter
              icon={<WaveIcon className="size-[18px]" />}
              tone="bg-fuchsia-50 text-fuchsia-600"
              title="Режим розмови за день"
              hint="Час від «Почати» до «Стоп»"
              used={usage.hands_free.used_seconds}
              limit={usage.hands_free.limit_seconds}
              format={formatMinutes}
            />
            <Meter
              icon={<BookIcon className="size-[18px]" />}
              tone="bg-amber-50 text-amber-600"
              title="Слова у словнику"
              hint="Скільки слів зберігається одночасно"
              used={usage.dictionary.used}
              limit={usage.dictionary.limit}
              format={(n) => String(n)}
            />
          </div>
        </section>

        {others.map((plan) => (
          <LockedPlan key={plan.id} plan={plan} />
        ))}
      </div>
    </>
  )
}

// Скільки використано з ліміту: число і смужка (жовта ближче до межі, червона на межі).
function Meter({
  icon,
  tone,
  title,
  hint,
  used,
  limit,
  format,
}: {
  icon: ReactNode
  tone: string
  title: string
  hint: string
  used: number
  limit: number | null
  format: (n: number) => string
}) {
  const ratio = limit ? Math.min(used / limit, 1) : limit === 0 ? 1 : 0
  const bar = ratio >= 1 ? 'bg-rose-500' : ratio >= 0.8 ? 'bg-amber-500' : 'bg-indigo-500'
  return (
    <div>
      <div className="flex items-start gap-3">
        <span className={`flex size-9 shrink-0 items-center justify-center rounded-lg ${tone}`}>{icon}</span>
        <div className="min-w-0 flex-1">
          <div className="flex items-baseline justify-between gap-2">
            <p className="text-sm font-medium text-slate-800">{title}</p>
            <p className="shrink-0 text-sm text-slate-600 tabular-nums">
              <span className="font-semibold text-slate-900">{format(used)}</span>
              {limit === null ? ' · без обмеження' : ` з ${format(limit)}`}
            </p>
          </div>
          <p className="text-xs text-slate-400">{hint}</p>
        </div>
      </div>
      {limit !== null && (
        <div
          className="mt-2 h-2 overflow-hidden rounded-full bg-slate-100"
          role="progressbar"
          aria-label={title}
          aria-valuemin={0}
          aria-valuemax={limit}
          aria-valuenow={Math.min(used, limit)}
        >
          <div className={`h-full rounded-full transition-all ${bar}`} style={{ width: `${ratio * 100}%` }} />
        </div>
      )}
    </div>
  )
}

// План, який поки не можна обрати: вміст розмитий, поверх напис «Скоро».
function LockedPlan({ plan }: { plan: Plan }) {
  const limit = (n: number | null, unit: string) => (n === null ? `Без обмеження: ${unit}` : `${n} ${unit}`)
  return (
    <section className="relative overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm" aria-label={`Тариф ${plan.name}, скоро`}>
      <div className="pointer-events-none p-5 blur-[5px] select-none sm:p-6" aria-hidden="true">
        <div className="flex items-center gap-2">
          <CrownIcon className="size-6 text-violet-600" />
          <h2 className="text-xl font-semibold text-slate-900">{plan.name}</h2>
        </div>
        <p className="mt-1 text-sm text-slate-500">Для тих, хто говорить щодня</p>
        <ul className="mt-5 space-y-3 text-sm text-slate-700">
          <li className="flex gap-2"><CheckIcon className="size-5 text-violet-600" />{limit(plan.daily_messages_limit, 'повідомлень на день')}</li>
          <li className="flex gap-2"><CheckIcon className="size-5 text-violet-600" />{limit(plan.daily_voice_minutes_limit, 'хв режиму розмови на день')}</li>
          <li className="flex gap-2"><CheckIcon className="size-5 text-violet-600" />{plan.dictionary_words_limit === null ? 'Словник без обмеження' : `${plan.dictionary_words_limit} слів у словнику`}</li>
        </ul>
        <div className="mt-6 rounded-xl bg-gradient-to-r from-indigo-600 via-violet-600 to-fuchsia-600 py-2.5 text-center text-sm font-semibold text-white">
          Перейти на {plan.name}
        </div>
      </div>
      <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 bg-white/40 p-6 text-center">
        <span className="flex size-11 items-center justify-center rounded-full bg-gradient-to-br from-indigo-500 to-fuchsia-500 text-white shadow-md">
          <CrownIcon className="size-5" />
        </span>
        <p className="text-base font-semibold text-slate-900">{plan.name} скоро</p>
        <p className="max-w-56 text-sm text-slate-600">Цей тариф поки недоступний</p>
      </div>
    </section>
  )
}

// Секунди -> «7 хв» або «1 год 05 хв».
function formatMinutes(seconds: number): string {
  const minutes = Math.floor(seconds / 60)
  if (minutes < 60) return `${minutes} хв`
  return `${Math.floor(minutes / 60)} год ${String(minutes % 60).padStart(2, '0')} хв`
}
