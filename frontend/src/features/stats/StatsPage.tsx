import { useEffect, useState, type ReactNode } from 'react'
import { AlertIcon, ArrowLeftIcon, SpinnerIcon } from '../../components/icons'
import { Link } from '../../components/Link'
import { formatMinutes } from '../plans/api'
import { BarChart } from './BarChart'
import { addDays, daysBetween, getStats, isoDate, STATS_MAX_DAYS, statsErrorText, type UserStats } from './api'

// Кольори рядів (перевірена категоріальна пара: розрізняються й при порушеннях кольорозору).
const YOU = '#257de0'
const ELSA = '#f47230'
const HANDS_FREE = '#6a4ce2'

const PRESETS = [7, 30, 90] as const

type Load = { status: 'loading' } | { status: 'error'; text: string } | { status: 'ready'; stats: UserStats }

const rowDate = new Intl.DateTimeFormat('uk-UA', { day: 'numeric', month: 'short', year: 'numeric' })
const parse = (iso: string) => {
  const [y, m, d] = iso.split('-').map(Number)
  return new Date(y, m - 1, d)
}
const minutesValue = (seconds: number) => Math.round((seconds / 60) * 10) / 10
const formatMinutesAxis = (m: number) => `${m.toLocaleString('uk-UA', { maximumFractionDigits: 1 })} хв`

// Статистика: період (швидкі кнопки або дві дати), підсумки, графіки по днях і таблиця.
export function StatsPage() {
  const [today] = useState(() => isoDate(new Date()))
  const [range, setRange] = useState(() => ({ from: addDays(today, -29), to: today }))
  const [load, setLoad] = useState<Load>({ status: 'loading' })
  const [attempt, setAttempt] = useState(0)

  const span = daysBetween(range.from, range.to) + 1
  const rangeError =
    span < 1 ? 'Початок має бути не пізніше кінця' : span > STATS_MAX_DAYS ? 'Період не довший за рік' : null

  useEffect(() => {
    if (rangeError) return
    let cancelled = false
    getStats(range.from, range.to)
      .then((stats) => !cancelled && setLoad({ status: 'ready', stats }))
      .catch((err) => !cancelled && setLoad({ status: 'error', text: statsErrorText(err) }))
    return () => {
      cancelled = true
    }
  }, [range.from, range.to, rangeError, attempt])

  const preset = range.to === today ? PRESETS.find((d) => addDays(today, -(d - 1)) === range.from) : undefined

  return (
    <>
      <header className="flex h-16 shrink-0 items-center gap-2 border-b border-slate-200/80 bg-white/80 px-3 backdrop-blur sm:px-6">
        <Link href="/" aria-label="До списку чатів" className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 md:hidden">
          <ArrowLeftIcon className="size-5" />
        </Link>
        <h1 className="flex-1 text-[17px] font-semibold tracking-tight text-slate-900">Статистика</h1>
      </header>

      <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain bg-slate-50 px-4 py-5 sm:px-8 sm:py-6">
        <div className="mx-auto max-w-4xl space-y-4">
          {/* Фільтр періоду: один рядок над графіками (переноситься на телефоні) */}
          <div className="flex flex-wrap items-end gap-3">
            <div className="flex rounded-xl border border-slate-200 bg-white p-1 shadow-sm" role="group" aria-label="Швидкий період">
              {PRESETS.map((d) => (
                <button
                  key={d}
                  type="button"
                  aria-pressed={preset === d}
                  onClick={() => setRange({ from: addDays(today, -(d - 1)), to: today })}
                  className={`rounded-lg px-3 py-1.5 text-sm font-medium transition ${
                    preset === d ? 'bg-indigo-600 text-white shadow-sm' : 'text-slate-600 hover:bg-slate-100'
                  }`}
                >
                  {d} днів
                </button>
              ))}
            </div>
            <div className="flex flex-1 flex-wrap items-end gap-2 sm:flex-none">
              <DateField label="З" value={range.from} max={today} onChange={(from) => setRange((r) => ({ ...r, from }))} />
              <DateField label="По" value={range.to} max={today} onChange={(to) => setRange((r) => ({ ...r, to }))} />
            </div>
          </div>
          {rangeError && (
            <p role="alert" className="flex items-center gap-2 text-sm text-rose-700">
              <AlertIcon className="size-4 shrink-0" /> {rangeError}
            </p>
          )}

          {load.status === 'loading' && (
            <p className="flex items-center gap-2 py-6 text-slate-500">
              <SpinnerIcon className="size-5 animate-spin" /> Завантажую статистику…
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

          {load.status === 'ready' && <Report stats={load.stats} />}
        </div>
      </div>
    </>
  )
}

function DateField({ label, value, max, onChange }: { label: string; value: string; max: string; onChange: (v: string) => void }) {
  return (
    <label className="flex flex-1 flex-col gap-1 text-xs font-medium text-slate-500 sm:flex-none">
      {label}
      <input
        type="date"
        value={value}
        max={max}
        required
        onChange={(e) => e.target.value && onChange(e.target.value)}
        className="min-w-0 rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 shadow-sm outline-none focus:border-indigo-400 focus:ring-4 focus:ring-indigo-100"
      />
    </label>
  )
}

function Report({ stats }: { stats: UserStats }) {
  const dates = stats.days.map((d) => d.date)
  const activeDays = stats.days.filter((d) => d.user_messages + d.assistant_messages + d.hands_free_seconds > 0).length
  const replies = stats.totals.user_messages + stats.totals.assistant_messages
  return (
    <>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Tile label="Ваших реплік" value={stats.totals.user_messages} swatch={YOU} />
        <Tile label="Відповідей Ельзи" value={stats.totals.assistant_messages} swatch={ELSA} />
        <Tile label="У режимі розмови" value={formatMinutes(stats.totals.hands_free_seconds)} swatch={HANDS_FREE} />
        <Tile label="Активних днів" value={`${activeDays} з ${stats.days.length}`} />
      </div>

      <Card
        title="Репліки по днях"
        subtitle={replies ? `Разом ${replies}: ви та Ельза` : 'За цей період розмов не було'}
        legend={[
          { name: 'Ви', color: YOU },
          { name: 'Ельза', color: ELSA },
        ]}
      >
        <BarChart
          title="Репліки по днях: ви та Ельза"
          dates={dates}
          series={[
            { name: 'Ви', color: YOU, values: stats.days.map((d) => d.user_messages) },
            { name: 'Ельза', color: ELSA, values: stats.days.map((d) => d.assistant_messages) },
          ]}
          format={(n) => String(Math.round(n))}
        />
      </Card>

      <Card
        title="Режим розмови по днях"
        subtitle={stats.totals.hands_free_seconds ? `Разом ${formatMinutes(stats.totals.hands_free_seconds)}` : 'За цей період режим розмови не вмикався'}
      >
        <BarChart
          title="Хвилини в режимі розмови по днях"
          dates={dates}
          series={[{ name: 'Хвилин', color: HANDS_FREE, values: stats.days.map((d) => minutesValue(d.hands_free_seconds)) }]}
          format={formatMinutesAxis}
          height={180}
        />
      </Card>

      {/* Таблиця: ті самі числа без графіка (доступність, точні значення) */}
      <details className="group rounded-2xl border border-slate-200 bg-white shadow-sm">
        <summary className="cursor-pointer list-none px-5 py-3.5 text-sm font-medium text-slate-700 marker:hidden">
          <span className="mr-1 inline-block transition group-open:rotate-90">›</span> Таблиця по днях
        </summary>
        <div className="max-h-96 overflow-auto border-t border-slate-100">
          <table className="w-full text-sm">
            <thead className="sticky top-0 bg-slate-50 text-left text-xs text-slate-500">
              <tr>
                <th className="px-4 py-2 font-medium sm:px-5">День</th>
                <th className="px-2 py-2 text-right font-medium">Ви</th>
                <th className="px-2 py-2 text-right font-medium">Ельза</th>
                <th className="px-4 py-2 text-right font-medium sm:px-5">Розмова</th>
              </tr>
            </thead>
            <tbody className="tabular-nums">
              {[...stats.days].reverse().map((d) => (
                <tr key={d.date} className="border-t border-slate-100 text-slate-700">
                  <td className="px-4 py-1.5 sm:px-5">{rowDate.format(parse(d.date))}</td>
                  <td className="px-2 py-1.5 text-right">{d.user_messages}</td>
                  <td className="px-2 py-1.5 text-right">{d.assistant_messages}</td>
                  <td className="px-4 py-1.5 text-right sm:px-5">{formatMinutes(d.hands_free_seconds)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </>
  )
}

function Tile({ label, value, swatch }: { label: string; value: ReactNode; swatch?: string }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white px-4 py-3 shadow-sm">
      <p className="flex items-center gap-1.5 text-xs font-medium text-slate-500">
        {swatch && <span className="size-2.5 shrink-0 rounded-sm" style={{ background: swatch }} />}
        {label}
      </p>
      <p className="mt-1 text-2xl font-semibold tracking-tight text-slate-900 tabular-nums">{value}</p>
    </div>
  )
}

function Card({
  title,
  subtitle,
  legend,
  children,
}: {
  title: string
  subtitle: string
  legend?: { name: string; color: string }[]
  children: ReactNode
}) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
      <div className="mb-3 flex flex-wrap items-start justify-between gap-x-4 gap-y-1">
        <div>
          <h2 className="text-base font-semibold text-slate-900">{title}</h2>
          <p className="text-sm text-slate-500">{subtitle}</p>
        </div>
        {legend && (
          <ul className="flex gap-3 text-sm text-slate-600">
            {legend.map((l) => (
              <li key={l.name} className="flex items-center gap-1.5">
                <span className="size-2.5 rounded-sm" style={{ background: l.color }} />
                {l.name}
              </li>
            ))}
          </ul>
        )}
      </div>
      {children}
    </section>
  )
}
