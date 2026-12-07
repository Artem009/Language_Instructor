import { useState, type FormEvent } from 'react'
import { AlertIcon, CheckIcon, LockIcon, MailIcon, SpinnerIcon, UserIcon } from '../../components/icons'
import { TextField } from '../../components/TextField'
import { ApiError, NetworkError, type ValidationIssue } from '../../lib/api'
import { register, type RegisterPayload, type User } from './api'
import { PasswordStrength } from './PasswordStrength'
import { LIMITS, validateAll, validateField, type FieldErrors } from './validation'

type Field = keyof RegisterPayload

const EMPTY: RegisterPayload = { name: '', email: '', password: '' }

export function RegisterForm() {
  const [values, setValues] = useState<RegisterPayload>(EMPTY)
  const [errors, setErrors] = useState<FieldErrors>({})
  const [touched, setTouched] = useState<Partial<Record<Field, boolean>>>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [user, setUser] = useState<User | null>(null)

  const update = (field: Field) => (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value
    setValues((v) => ({ ...v, [field]: value }))
    // Після першої взаємодії з полем перевіряємо його «на льоту».
    if (touched[field]) setErrors((errs) => ({ ...errs, [field]: validateField(field, value) }))
  }

  const blur = (field: Field) => () => {
    setTouched((t) => ({ ...t, [field]: true }))
    setErrors((errs) => ({ ...errs, [field]: validateField(field, values[field]) }))
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setFormError(null)

    const clientErrors = validateAll(values)
    setTouched({ name: true, email: true, password: true })
    setErrors(clientErrors)
    if (Object.keys(clientErrors).length) return

    setSubmitting(true)
    try {
      const created = await register({ ...values, name: values.name.trim(), email: values.email.trim() })
      setUser(created)
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        setErrors({ email: 'Цей email уже зареєстрований' })
      } else if (err instanceof ApiError && err.status === 422 && Array.isArray(err.detail)) {
        const serverErrors: FieldErrors = {}
        for (const issue of err.detail as ValidationIssue[]) {
          const field = issue.loc.at(-1)
          if (field === 'name' || field === 'email' || field === 'password') {
            serverErrors[field] = validateField(field, values[field]) ?? 'Перевірте це поле'
          }
        }
        setErrors(serverErrors)
        if (!Object.keys(serverErrors).length) setFormError('Перевірте введені дані')
      } else if (err instanceof NetworkError) {
        setFormError('Не вдається зв’язатися із сервером. Перевірте, чи запущений бекенд.')
      } else {
        setFormError('Щось пішло не так. Спробуйте ще раз за хвилину.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  if (user) return <RegisterSuccess user={user} onReset={() => { setUser(null); setValues(EMPTY); setTouched({}) }} />

  return (
    <form onSubmit={onSubmit} noValidate className="space-y-5">
      {formError && (
        <div role="alert" className="animate-fade-up flex gap-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          <AlertIcon className="mt-0.5 size-5 shrink-0" />
          <p>{formError}</p>
        </div>
      )}

      <TextField
        label="Ім'я"
        icon={UserIcon}
        name="name"
        autoComplete="name"
        placeholder="Як до вас звертатися?"
        maxLength={LIMITS.nameMax}
        value={values.name}
        onChange={update('name')}
        onBlur={blur('name')}
        error={errors.name}
        disabled={submitting}
        autoFocus
      />
      <TextField
        label="Email"
        icon={MailIcon}
        name="email"
        type="email"
        inputMode="email"
        autoComplete="email"
        placeholder="you@example.com"
        maxLength={LIMITS.emailMax}
        value={values.email}
        onChange={update('email')}
        onBlur={blur('email')}
        error={errors.email}
        disabled={submitting}
      />
      <TextField
        label="Пароль"
        icon={LockIcon}
        name="password"
        type="password"
        autoComplete="new-password"
        placeholder="Щонайменше 8 символів"
        maxLength={LIMITS.passwordMax}
        value={values.password}
        onChange={update('password')}
        onBlur={blur('password')}
        error={errors.password}
        disabled={submitting}
        hint={<PasswordStrength password={values.password} />}
      />

      <button
        type="submit"
        disabled={submitting}
        className="relative flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-indigo-600 via-violet-600 to-fuchsia-600 px-4 py-3.5 text-[15px] font-semibold text-white shadow-lg shadow-indigo-500/25 transition hover:shadow-xl hover:shadow-indigo-500/30 hover:brightness-110 focus-visible:ring-4 focus-visible:ring-indigo-200 focus-visible:outline-none active:scale-[0.99] disabled:cursor-wait disabled:opacity-80"
      >
        {submitting ? (
          <>
            <SpinnerIcon className="size-5 animate-spin" />
            Створюємо акаунт…
          </>
        ) : (
          'Створити акаунт'
        )}
      </button>

      <p className="text-center text-sm text-slate-500">
        Уже маєте акаунт?{' '}
        <span className="cursor-not-allowed font-medium text-indigo-600/60" title="Сторінка входу скоро з’явиться">
          Увійти
        </span>
      </p>
    </form>
  )
}

function RegisterSuccess({ user, onReset }: { user: User; onReset: () => void }) {
  return (
    <div className="animate-fade-up py-6 text-center">
      <div className="mx-auto mb-5 flex size-16 items-center justify-center rounded-full bg-emerald-100 ring-8 ring-emerald-50">
        <CheckIcon className="size-8 text-emerald-600" />
      </div>
      <h2 className="text-2xl font-semibold tracking-tight text-slate-900">Вітаємо, {user.name}!</h2>
      <p className="mt-2 text-slate-600">
        Акаунт <span className="font-medium text-slate-800">{user.email}</span> створено.
        <br />
        Скоро тут з’явиться вхід і перша розмова англійською.
      </p>
      <button
        type="button"
        onClick={onReset}
        className="mt-6 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50 focus-visible:ring-4 focus-visible:ring-indigo-100 focus-visible:outline-none"
      >
        Зареєструвати інший акаунт
      </button>
    </div>
  )
}
