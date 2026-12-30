import { useState, type FormEvent } from 'react'
import { AlertIcon, LogoIcon, SpinnerIcon } from '../../components/icons'
import { errorText } from '../chat/api'
import { DeleteAccountCard } from '../profile/DeleteAccountCard'
import { acceptConsents, allChecked, CONSENTS_OUTDATED, isConsentsOutdated, type CheckedBoxes, type ConsentsStatus } from './api'
import { ConsentCheckboxes } from './ConsentCheckboxes'

type Props = { status: ConsentsStatus; email: string; onAccepted: () => void; onLogout: () => void }

// Замість застосунку, поки не прийнято чинні версії згод: акаунт створено до їх появи
// або текст оновився. Хто не згоден, може вийти або видалити акаунт.
export function ConsentGate({ status, email, onAccepted, onLogout }: Props) {
  const pending = status.consents.filter((c) => c.accepted_at === null).map((c) => c.kind)
  // Щось уже прийнято раніше: отже, це нова версія, а не перше прийняття.
  const updated = pending.length < status.consents.length
  const [checked, setChecked] = useState<CheckedBoxes>({})
  const [submitted, setSubmitted] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [outdated, setOutdated] = useState(false)
  const [declining, setDeclining] = useState(false)

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setSubmitted(true)
    setError(null)
    if (saving || !allChecked(pending, checked)) return
    setSaving(true)
    try {
      await acceptConsents(pending)
      onAccepted()
    } catch (err) {
      setOutdated(isConsentsOutdated(err))
      setError(isConsentsOutdated(err) ? CONSENTS_OUTDATED : errorText(err))
      setSaving(false)
    }
  }

  return (
    <main className="flex min-h-full items-center justify-center bg-slate-50 px-4 py-8 sm:px-6">
      <div className="w-full max-w-md">
        <div className="mb-6 flex items-center gap-2.5">
          <LogoIcon className="size-9" />
          <span className="text-lg font-semibold tracking-tight">Language Instructor</span>
        </div>

        <form onSubmit={onSubmit} noValidate className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">{updated ? 'Ми оновили умови' : 'Потрібна ваша згода'}</h1>
          <p className="mt-2 mb-5 text-sm text-slate-500">
            {updated
              ? 'Щоб користуватися застосунком далі, прийміть нову версію.'
              : 'У застосунку з’явилися умови користування й політика конфіденційності. Прийміть їх, щоб продовжити. Ваші чати й словник на місці.'}
          </p>

          {error && (
            <div role="alert" className="animate-fade-up mb-4 flex gap-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
              <AlertIcon className="mt-0.5 size-5 shrink-0" />
              <div>
                <p>{error}</p>
                {outdated && (
                  <button type="button" onClick={() => window.location.reload()} className="mt-1 font-semibold underline underline-offset-2">
                    Оновити сторінку
                  </button>
                )}
              </div>
            </div>
          )}

          <ConsentCheckboxes kinds={pending} checked={checked} onChange={setChecked} showErrors={submitted} disabled={saving} />

          <button
            type="submit"
            disabled={saving}
            className="mt-6 flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-indigo-600 via-violet-600 to-fuchsia-600 px-4 py-3.5 text-[15px] font-semibold text-white shadow-lg shadow-indigo-500/25 transition hover:brightness-110 focus-visible:ring-4 focus-visible:ring-indigo-200 focus-visible:outline-none disabled:cursor-wait disabled:opacity-80"
          >
            {saving && <SpinnerIcon className="size-5 animate-spin" />}
            {saving ? 'Зберігаємо…' : 'Прийняти й продовжити'}
          </button>
        </form>

        <div className="mt-5 flex flex-wrap items-center justify-center gap-x-5 gap-y-2 text-sm text-slate-500">
          <button type="button" onClick={onLogout} className="underline-offset-2 transition hover:text-slate-700 hover:underline">
            Вийти
          </button>
          {!declining && (
            <button type="button" onClick={() => setDeclining(true)} className="underline-offset-2 transition hover:text-slate-700 hover:underline">
              Не погоджуюся, видалити акаунт
            </button>
          )}
        </div>
        {declining && <DeleteAccountCard email={email} />}
      </div>
    </main>
  )
}
