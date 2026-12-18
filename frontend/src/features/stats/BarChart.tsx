import { useEffect, useLayoutEffect, useRef, useState } from 'react'

export type Series = { name: string; color: string; values: number[] }

type Props = {
  // Підпис для екранних читачів
  title: string
  // Дати стовпчиків (YYYY-MM-DD)
  dates: string[]
  // Один або кілька рядів; кілька складаються стовпчиком (stacked)
  series: Series[]
  // Як показати значення в підказці й на осі
  format: (n: number) => string
  height?: number
}

const shortDate = new Intl.DateTimeFormat('uk-UA', { day: 'numeric', month: 'short' })
const longDate = new Intl.DateTimeFormat('uk-UA', { weekday: 'short', day: 'numeric', month: 'long', year: 'numeric' })
const parse = (iso: string) => {
  const [y, m, d] = iso.split('-').map(Number)
  return new Date(y, m - 1, d)
}

// «Красиві» поділки осі: 0, крок, 2·крок… не менше за максимум.
function niceTicks(max: number, count = 4): number[] {
  if (max <= 0) return [0, 1]
  const raw = max / count
  const pow = 10 ** Math.floor(Math.log10(raw))
  const step = [1, 2, 2.5, 5, 10].map((k) => k * pow).find((s) => s >= raw) ?? raw
  const ticks = []
  for (let v = 0; v < max + step * 0.999; v += step) ticks.push(Math.round(v * 100) / 100)
  return ticks
}

const MARGIN = { top: 8, right: 4, bottom: 24, left: 36 }
const GAP = 2 // проміжок кольору фону між стовпчиками й сегментами
const MAX_BAR = 24
const RADIUS = 4

// Стовпчиковий графік по днях на SVG: тонкі стовпчики з заокругленим верхом, сітка, підписи дат,
// підказка при наведенні або дотику (вся колонка дня реагує, не лише стовпчик).
export function BarChart({ title, dates, series, format, height = 220 }: Props) {
  const boxRef = useRef<HTMLDivElement>(null)
  const [width, setWidth] = useState(0)
  const [active, setActive] = useState<number | null>(null)

  useLayoutEffect(() => {
    const el = boxRef.current
    if (!el) return
    setWidth(el.clientWidth)
    const ro = new ResizeObserver(() => setWidth(el.clientWidth))
    ro.observe(el)
    return () => ro.disconnect()
  }, [])

  // Дотик поза графіком ховає підказку (на телефоні наведення немає).
  useEffect(() => {
    if (active === null) return
    const hide = (e: PointerEvent) => {
      if (!boxRef.current?.contains(e.target as Node)) setActive(null)
    }
    document.addEventListener('pointerdown', hide)
    return () => document.removeEventListener('pointerdown', hide)
  }, [active])

  const n = dates.length
  const totals = dates.map((_, i) => series.reduce((sum, s) => sum + s.values[i], 0))
  const ticks = niceTicks(Math.max(...totals, 0))
  const top = ticks[ticks.length - 1]
  const plotW = Math.max(width - MARGIN.left - MARGIN.right, 0)
  const plotH = height - MARGIN.top - MARGIN.bottom
  const slot = n ? plotW / n : 0
  const barW = Math.max(Math.min(slot - GAP, MAX_BAR), 1)
  const y = (v: number) => MARGIN.top + plotH - (v / top) * plotH
  // Підписи дат без накладання: не частіше, ніж раз на ~56px.
  const labelEvery = Math.max(1, Math.ceil(56 / Math.max(slot, 1)))

  return (
    <div ref={boxRef} className="relative w-full select-none" style={{ height }}>
      {width > 0 && (
        <svg width={width} height={height} role="img" aria-label={title} className="block overflow-visible">
          {ticks.map((t) => (
            <g key={t}>
              <line x1={MARGIN.left} x2={width - MARGIN.right} y1={y(t)} y2={y(t)} stroke={t === 0 ? '#cbd5e1' : '#eef2f7'} />
              <text x={MARGIN.left - 6} y={y(t)} dy="0.32em" textAnchor="end" className="fill-slate-400 text-[11px] tabular-nums">
                {format(t)}
              </text>
            </g>
          ))}
          {dates.map((date, i) => {
            const cx = MARGIN.left + slot * i + slot / 2
            let acc = 0
            // Знизу вгору; верхній непорожній сегмент отримує заокруглення.
            const topIndex = series.map((s) => s.values[i] > 0).lastIndexOf(true)
            return (
              <g key={date} opacity={active === null || active === i ? 1 : 0.45}>
                {series.map((s, si) => {
                  const v = s.values[i]
                  if (v <= 0) return null
                  // Сегмент над іншим відступає на GAP (проміжок кольору фону).
                  const yBottom = y(acc) - (acc > 0 ? GAP : 0)
                  acc += v
                  const yTop = Math.min(y(acc), yBottom - 1.5)
                  const h = yBottom - yTop
                  const r = si === topIndex ? Math.min(RADIUS, barW / 2, h) : 0
                  const x = cx - barW / 2
                  return (
                    <path
                      key={s.name}
                      fill={s.color}
                      d={`M${x},${yTop + h} V${yTop + r} Q${x},${yTop} ${x + r},${yTop} H${x + barW - r} Q${x + barW},${yTop} ${x + barW},${yTop + r} V${yTop + h} Z`}
                    />
                  )
                })}
                {i % labelEvery === 0 && (
                  <text x={cx} y={height - 6} textAnchor="middle" className="fill-slate-400 text-[11px]">
                    {shortDate.format(parse(date))}
                  </text>
                )}
                {/* Зона наведення/дотику: уся колонка дня */}
                <rect
                  x={MARGIN.left + slot * i}
                  y={MARGIN.top}
                  width={slot}
                  height={plotH}
                  fill="transparent"
                  onPointerEnter={(e) => e.pointerType === 'mouse' && setActive(i)}
                  onPointerLeave={(e) => e.pointerType === 'mouse' && setActive(null)}
                  onPointerDown={() => setActive(i)}
                />
              </g>
            )
          })}
        </svg>
      )}
      {active !== null && width > 0 && (
        <Tooltip
          left={Math.min(Math.max(MARGIN.left + slot * active + slot / 2, 90), width - 90)}
          top={Math.max(y(totals[active]) - 8, 0)}
          date={dates[active]}
          series={series}
          index={active}
          total={totals[active]}
          format={format}
        />
      )}
    </div>
  )
}

function Tooltip({
  left,
  top,
  date,
  series,
  index,
  total,
  format,
}: {
  left: number
  top: number
  date: string
  series: Series[]
  index: number
  total: number
  format: (n: number) => string
}) {
  return (
    <div
      role="status"
      className="pointer-events-none absolute z-10 w-44 -translate-x-1/2 -translate-y-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs shadow-lg"
      style={{ left, top }}
    >
      <p className="font-medium text-slate-900 first-letter:uppercase">{longDate.format(parse(date))}</p>
      <ul className="mt-1 space-y-0.5">
        {series.map((s) => (
          <li key={s.name} className="flex items-center gap-1.5 text-slate-600">
            <span className="size-2 shrink-0 rounded-sm" style={{ background: s.color }} />
            <span className="flex-1">{s.name}</span>
            <span className="font-medium text-slate-900 tabular-nums">{format(s.values[index])}</span>
          </li>
        ))}
        {series.length > 1 && (
          <li className="flex justify-between border-t border-slate-100 pt-0.5 text-slate-600">
            <span>Разом</span>
            <span className="font-medium text-slate-900 tabular-nums">{format(total)}</span>
          </li>
        )}
      </ul>
    </div>
  )
}
