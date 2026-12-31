import { useState, type FormEvent } from 'react'
import { AlertIcon, LockIcon, SpinnerIcon, TrashIcon } from '../../components/icons'
import { TextField } from '../../components/TextField'
import { clearToken, setAccountDeleted } from '../../lib/auth'
import { navigate } from '../../lib/router'
import { LIMITS } from '../auth/validation'
import { deleteAccount, deleteAccountErrorText } from './api'

// Видалення акаунта: кнопка відкриває попередження, підтвердження поточним паролем.
export function DeleteAccountCard({ email }: { email: string }) {
  const [open, setOpen] = useState(false)
  const [password, setPassword] = useState('')
  const [deleting, setDeleting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  function close() {
    setOpen(false)
    setPassword('')
    setError(null)
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    if (deleting) return
    if (!password) {
      setError('Введіть пароль')
      return
    }
    setDeleting(true)
    setError(null)
    try {
      await deleteAccount(password)
    } catch (err) {
      setError(deleteAccountErrorText(err))
      setDeleting(false)
      return
    }
    // Сесій на сервері вже немає: стираємо токен і показуємо підтвердження на сторінці входу.
    setAccountDeleted()
    clearToken()
    navigate('/login', { replace: true })
  }

  return (
    <section className="mt-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
      <h2 className="text-base font-semibold text-slate-900">Видалення акаунта</h2>
      <p className="mt-1 text-sm text-slate-500">Акаунт і всі ваші дані буде стерто назавжди.</p>

      {!open ? (
        <button
          type="button"
          onClick={() => setOpen(true)}
          className="mt-4 flex items-center gap-2 rounded-xl border border-rose-200 bg-white px-4 py-2.5 text-sm font-medium text-rose-700 shadow-sm transition hover:bg-rose-50 focus-visible:ring-4 focus-visible:ring-rose-100 focus-visible:outline-none"
        >
          <TrashIcon className="size-4" /> Видалити акаунт
        </button>
      ) : (
        <form onSubmit={onSubmit} noValidate className="animate-fade-up mt-4">
          <div role="alert" className="flex gap-3 rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-800">
            <AlertIcon className="mt-0.5 size-5 shrink-0" />
            <div>
              <p className="font-semibold">Відновити акаунт буде неможливо</p>
              <p className="mt-1">Назавжди зникнуть:</p>
              <ul className="mt-1 list-disc space-y-0.5 pl-5">
                <li>усі чати й повідомлення</li>
                <li>словник і прогрес карток</li>
                <li>ваші персонажі</li>
                <li>статистика й налаштування</li>
              </ul>
              <p className="mt-2">На всіх пристроях відбудеться вихід з акаунта.</p>
            </div>
          </div>

          <div className="mt-4">
            {/* Для менеджера паролів: чий це пароль. */}
            <input type="email" name="email" autoComplete="username" value={email} readOnly hidden />
            <TextField
              label="Щоб підтвердити, введіть свій пароль"
              icon={LockIcon}
              name="password"
              type="password"
              autoComplete="current-password"
              placeholder="Ваш пароль"
              maxLength={LIMITS.passwordMax}
              value={password}
              onChange={(e) => {
                setPassword(e.target.value)
                setError(null)
              }}
              error={error ?? undefined}
              disabled={deleting}
              autoFocus
            />
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-2">
            <button
              type="submit"
              disabled={!password || deleting}
              className="flex items-center gap-2 rounded-xl bg-rose-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-rose-700 focus-visible:ring-4 focus-visible:ring-rose-200 focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:bg-rose-600"
            >
              {deleting && <SpinnerIcon className="size-4 animate-spin" />}
              {deleting ? 'Видаляємо…' : 'Видалити назавжди'}
            </button>
            <button
              type="button"
              onClick={close}
              disabled={deleting}
              className="rounded-xl px-4 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-slate-100 disabled:opacity-50"
            >
              Скасувати
            </button>
          </div>
        </form>
      )}
    </section>
  )
}
