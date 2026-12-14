import { useEffect, useId, useState, type FormEvent, type ReactNode } from 'react'
import { AlertIcon, ArrowLeftIcon, CheckIcon, ChevronDownIcon, SpinnerIcon } from '../../components/icons'
import { Link } from '../../components/Link'
import type { Level, User } from '../auth/api'
import { getLanguages, LEVELS, profileErrorText, updateProfile, type Language } from './api'

type Form = { target_language: string; native_language: string; level: Level }

type Load = { status: 'loading' } | { status: 'error'; text: string } | { status: 'ready'; languages: Language[] }

// Варіанти для ролі: дозволені мови плюс поточне значення (навіть якщо мова прихована).
function optionsFor(languages: Language[], role: 'can_target' | 'can_native', current: string) {
  return languages.filter((l) => l[role] || l.code === current)
}

// Профіль: мова, яку вивчаю, рідна мова і рівень. Мова інтерфейсу лишається українською.
export function ProfilePage({ user, onSaved }: { user: User; onSaved: (user: User) => void }) {
  const [load, setLoad] = useState<Load>({ status: 'loading' })
  const [attempt, setAttempt] = useState(0)
  const [form, setForm] = useState<Form>({
    target_language: user.target_language,
    native_language: user.native_language,
    level: user.level,
  })
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    getLanguages()
      .then((languages) => !cancelled && setLoad({ status: 'ready', languages }))
      .catch((err) => !cancelled && setLoad({ status: 'error', text: profileErrorText(err) }))
    return () => {
      cancelled = true
    }
  }, [attempt])

  const changed =
    form.target_language !== user.target_language ||
    form.native_language !== user.native_language ||
    form.level !== user.level
  const sameLanguages = form.target_language === form.native_language

  function update(patch: Partial<Form>) {
    setForm((f) => ({ ...f, ...patch }))
    setSaved(false)
    setError(null)
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    if (!changed || sameLanguages) return
    setSaving(true)
    setError(null)
    try {
      // Надсилаємо лише змінені поля: незмінну приховану мову сервер і так прийме.
      const patch: Partial<Form> = {}
      if (form.target_language !== user.target_language) patch.target_language = form.target_language
      if (form.native_language !== user.native_language) patch.native_language = form.native_language
      if (form.level !== user.level) patch.level = form.level
      onSaved(await updateProfile(patch))
      setSaved(true)
    } catch (err) {
      setError(profileErrorText(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <>
      <header className="flex h-16 shrink-0 items-center gap-2 border-b border-slate-200/80 bg-white/80 px-3 backdrop-blur sm:px-6">
        <Link href="/" aria-label="До списку чатів" className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 md:hidden">
          <ArrowLeftIcon className="size-5" />
        </Link>
        <h1 className="flex-1 text-[17px] font-semibold tracking-tight text-slate-900">Профіль</h1>
      </header>

      <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain bg-slate-50 px-4 py-6 sm:px-8">
        <div className="mx-auto max-w-xl">
          <div className="mb-5 flex items-center gap-3">
            <div className="flex size-12 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-indigo-500 to-fuchsia-500 text-lg font-semibold text-white">
              {user.name.trim().charAt(0).toUpperCase()}
            </div>
            <div className="min-w-0">
              <p className="truncate text-lg font-semibold text-slate-900">{user.name}</p>
              <p className="truncate text-sm text-slate-500">{user.email}</p>
            </div>
          </div>

          {load.status === 'loading' && (
            <p className="flex items-center gap-2 py-6 text-slate-500">
              <SpinnerIcon className="size-5 animate-spin" /> Завантажую мови…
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

          {load.status === 'ready' && (
            <form onSubmit={onSubmit} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
              <h2 className="text-base font-semibold text-slate-900">Мови й рівень</h2>
              <p className="mt-1 text-sm text-slate-500">Ельза говорить мовою, яку ви вивчаєте, і пояснює рідною.</p>

              <div className="mt-5 space-y-4">
                <Select
                  label="Вивчаю"
                  value={form.target_language}
                  onChange={(v) => update({ target_language: v })}
                >
                  {optionsFor(load.languages, 'can_target', user.target_language).map((l) => (
                    <option key={l.code} value={l.code}>
                      {l.name_native}
                    </option>
                  ))}
                </Select>

                <Select
                  label="Рідна мова"
                  hint="Нею Ельза пояснює слова, нею ж перекладаються слова у словнику."
                  value={form.native_language}
                  onChange={(v) => update({ native_language: v })}
                >
                  {optionsFor(load.languages, 'can_native', user.native_language).map((l) => (
                    <option key={l.code} value={l.code}>
                      {l.name_native}
                    </option>
                  ))}
                </Select>

                <Select label="Рівень" value={form.level} onChange={(v) => update({ level: v as Level })}>
                  {LEVELS.map((l) => (
                    <option key={l.value} value={l.value}>
                      {l.label}
                    </option>
                  ))}
                </Select>
              </div>

              {form.target_language !== user.target_language && !sameLanguages && (
                <p className="mt-4 rounded-xl bg-amber-50 px-3 py-2 text-sm text-amber-800">
                  Словник і картки показують слова лише мови, яку ви вивчаєте. Слова інших мов нікуди не зникнуть і
                  повернуться, якщо обрати мову знову.
                </p>
              )}
              {sameLanguages && (
                <p role="alert" className="mt-4 flex items-center gap-2 text-sm text-rose-700">
                  <AlertIcon className="size-4 shrink-0" /> Мова, яку вивчаєте, має відрізнятися від рідної
                </p>
              )}
              {error && (
                <p role="alert" className="mt-4 flex items-center gap-2 text-sm text-rose-700">
                  <AlertIcon className="size-4 shrink-0" /> {error}
                </p>
              )}

              <div className="mt-5 flex items-center gap-3">
                <button
                  type="submit"
                  disabled={!changed || sameLanguages || saving}
                  className="flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-indigo-600 via-violet-600 to-fuchsia-600 px-5 py-2.5 text-sm font-semibold text-white shadow-md shadow-indigo-500/20 transition hover:brightness-110 focus-visible:ring-4 focus-visible:ring-indigo-200 focus-visible:outline-none active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-50 disabled:shadow-none disabled:hover:brightness-100"
                >
                  {saving && <SpinnerIcon className="size-4 animate-spin" />}
                  Зберегти
                </button>
                {saved && !changed && (
                  <span className="flex items-center gap-1.5 text-sm font-medium text-emerald-700" aria-live="polite">
                    <CheckIcon className="size-4" /> Збережено
                  </span>
                )}
              </div>
            </form>
          )}
        </div>
      </div>
    </>
  )
}

function Select({
  label,
  hint,
  value,
  onChange,
  children,
}: {
  label: string
  hint?: string
  value: string
  onChange: (value: string) => void
  children: ReactNode
}) {
  const id = useId()
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium text-slate-700">
        {label}
      </label>
      <div className="relative">
        <select
          id={id}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          className="w-full cursor-pointer appearance-none rounded-xl border border-slate-200 bg-white px-3.5 py-3 pr-10 text-base text-slate-900 shadow-sm transition hover:border-slate-300 focus:border-indigo-400 focus:ring-4 focus:ring-indigo-100 focus:outline-none"
        >
          {children}
        </select>
        <ChevronDownIcon className="pointer-events-none absolute top-1/2 right-3.5 size-5 -translate-y-1/2 text-slate-400" />
      </div>
      {hint && <p className="mt-1.5 text-xs text-slate-500">{hint}</p>}
    </div>
  )
}
