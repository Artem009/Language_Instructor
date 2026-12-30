import { useEffect, useRef, useState } from 'react'
import { BookIcon, CheckIcon, SpinnerIcon } from '../../components/icons'
import type { VocabMode } from '../chat/api'

const MODES: { value: VocabMode; label: string; short: string; hint: string }[] = [
  { value: 'off', label: 'Вимкнено', short: 'Вимк', hint: 'Слова зі словника не тренуються' },
  { value: 'auto', label: 'Авто', short: 'Авто', hint: 'Найслабші слова зі словника' },
  { value: 'manual', label: 'Вручну', short: 'Вручну', hint: 'Слова, позначені галочкою' },
]

// Кнопка в шапці чату: як персонаж тренує слова зі словника. Список відкривається під кнопкою.
// onChange міняє режим одразу (оптимістично) і кидає помилку, якщо сервер не зберіг
// (тоді батько вже повернув старий режим, а меню лишається відкритим з текстом помилки).
export function VocabModeMenu({
  mode,
  onChange,
}: {
  mode: VocabMode
  onChange: (mode: VocabMode) => Promise<void>
}) {
  const [open, setOpen] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const rootRef = useRef<HTMLDivElement>(null)
  const current = MODES.find((m) => m.value === mode) ?? MODES[0]
  const on = mode !== 'off'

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

  return (
    <div ref={rootRef} className="relative shrink-0">
      <button
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label={`Тренування слів: ${current.label}`}
        title="Як тренувати слова зі словника в розмові"
        onClick={() => {
          setOpen((v) => !v)
          setError(null)
        }}
        className={`flex items-center gap-1.5 rounded-xl border px-2.5 py-2 text-sm sm:px-3 font-medium transition focus-visible:ring-4 focus-visible:ring-indigo-200 focus-visible:outline-none ${
          on
            ? 'border-transparent bg-emerald-100 text-emerald-900 ring-1 ring-emerald-300'
            : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
        } ${error ? 'ring-2 ring-rose-300' : ''}`}
      >
        {saving ? <SpinnerIcon className="size-4 animate-spin" /> : <BookIcon className="size-4" />}
        <span className="hidden sm:inline">Слова: {current.short}</span>
      </button>
      {open && (
        <div
          role="menu"
          aria-label="Тренування слів"
          // На телефоні меню на всю ширину під шапкою (кнопка не з краю, справа-зліва не влазить).
          className="fixed inset-x-3 top-16 z-30 overflow-hidden sm:absolute sm:inset-x-auto sm:top-auto sm:right-0 sm:mt-2 sm:w-64 rounded-2xl border border-slate-200 bg-white p-1.5 shadow-xl shadow-slate-900/10"
        >
          <p className="px-3 pt-2 pb-1.5 text-xs font-medium tracking-wide text-slate-400 uppercase">Тренування слів у розмові</p>
          {MODES.map((m) => (
            <button
              key={m.value}
              type="button"
              role="menuitemradio"
              aria-checked={m.value === mode}
              disabled={saving}
              onClick={async () => {
                if (m.value === mode) return setOpen(false)
                setSaving(true)
                setError(null)
                try {
                  await onChange(m.value)
                  setOpen(false)
                } catch (err) {
                  setError(err instanceof Error && err.message ? err.message : 'Не вдалося зберегти')
                } finally {
                  setSaving(false)
                }
              }}
              className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left transition hover:bg-slate-50 disabled:cursor-wait ${
                m.value === mode ? 'bg-emerald-50' : ''
              }`}
            >
              <span className="min-w-0 flex-1">
                <span className="block text-sm font-medium text-slate-900">{m.label}</span>
                <span className="block text-xs text-slate-500">{m.hint}</span>
              </span>
              {m.value === mode && <CheckIcon className="size-4 shrink-0 text-emerald-600" />}
            </button>
          ))}
          {error && (
            <p role="alert" className="px-3 pt-1 pb-2 text-xs text-rose-600">
              {error}
            </p>
          )}
        </div>
      )}
    </div>
  )
}
