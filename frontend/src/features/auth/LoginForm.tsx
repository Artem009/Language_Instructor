import { useEffect, useState, type FormEvent } from 'react'
import { AlertIcon, CheckIcon, LockIcon, MailIcon, SpinnerIcon } from '../../components/icons'
import { Link } from '../../components/Link'
import { TextField } from '../../components/TextField'
import { ApiError, NetworkError } from '../../lib/api'
import { consumeAccountDeleted, peekAccountDeleted, setToken } from '../../lib/auth'
import { navigate } from '../../lib/router'
import { login, type LoginPayload } from './api'
import { LIMITS, validateField } from './validation'

type Field = keyof LoginPayload
type Errors = Partial<Record<Field, string>>

function validate(field: Field, value: string): string | undefined {
  if (field === 'email') return validateField('email', value)
  if (!value) return 'Введіть пароль'
  if (value.length > LIMITS.passwordMax) return `Не більше ${LIMITS.passwordMax} символів`
}

export function LoginForm() {
  const [values, setValues] = useState<LoginPayload>({ email: '', password: '' })
  const [errors, setErrors] = useState<Errors>({})
  const [touched, setTouched] = useState<Partial<Record<Field, boolean>>>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [accountDeleted] = useState(peekAccountDeleted)

  // Прапорець стираємо одразу: після перезавантаження сторінки повідомлення вже не з'явиться.
  useEffect(() => consumeAccountDeleted(), [])

  const update = (field: Field) => (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value
    setValues((v) => ({ ...v, [field]: value }))
    if (touched[field]) setErrors((errs) => ({ ...errs, [field]: validate(field, value) }))
  }

  const blur = (field: Field) => () => {
    // Порожнє поле не підсвічуємо при втраті фокусу: інакше форма «стрибає» під курсором,
    // і клік по посиланню під нею промахується. Порожні поля перевіримо при відправці.
    if (!values[field] && !touched[field]) return
    setTouched((t) => ({ ...t, [field]: true }))
    setErrors((errs) => ({ ...errs, [field]: validate(field, values[field]) }))
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setFormError(null)

    const clientErrors: Errors = {}
    for (const field of ['email', 'password'] as const) {
      const error = validate(field, values[field])
      if (error) clientErrors[field] = error
    }
    setTouched({ email: true, password: true })
    setErrors(clientErrors)
    if (Object.keys(clientErrors).length) return

    setSubmitting(true)
    try {
      const { access_token } = await login({ email: values.email.trim(), password: values.password })
      setToken(access_token)
      navigate('/', { replace: true })
      return
    } catch (err) {
      if (err instanceof ApiError && (err.status === 401 || err.status === 422)) {
        setFormError('Неправильний email або пароль')
      } else if (err instanceof NetworkError) {
        setFormError('Не вдається зв’язатися із сервером. Перевірте, чи запущений бекенд.')
      } else {
        setFormError('Щось пішло не так. Спробуйте ще раз за хвилину.')
      }
    }
    setSubmitting(false)
  }

  return (
    <form onSubmit={onSubmit} noValidate className="space-y-5">
      {accountDeleted && !formError && (
        <div role="status" className="animate-fade-up flex gap-3 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          <CheckIcon className="mt-0.5 size-5 shrink-0" />
          <p>Акаунт і всі ваші дані видалено.</p>
        </div>
      )}
      {formError && (
        <div role="alert" className="animate-fade-up flex gap-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          <AlertIcon className="mt-0.5 size-5 shrink-0" />
          <p>{formError}</p>
        </div>
      )}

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
        autoFocus
      />
      <TextField
        label="Пароль"
        icon={LockIcon}
        name="password"
        type="password"
        autoComplete="current-password"
        placeholder="Ваш пароль"
        maxLength={LIMITS.passwordMax}
        value={values.password}
        onChange={update('password')}
        onBlur={blur('password')}
        error={errors.password}
        disabled={submitting}
      />

      <button
        type="submit"
        disabled={submitting}
        className="relative flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-indigo-600 via-violet-600 to-fuchsia-600 px-4 py-3.5 text-[15px] font-semibold text-white shadow-lg shadow-indigo-500/25 transition hover:shadow-xl hover:shadow-indigo-500/30 hover:brightness-110 focus-visible:ring-4 focus-visible:ring-indigo-200 focus-visible:outline-none active:scale-[0.99] disabled:cursor-wait disabled:opacity-80"
      >
        {submitting ? (
          <>
            <SpinnerIcon className="size-5 animate-spin" />
            Входимо…
          </>
        ) : (
          'Увійти'
        )}
      </button>

      <p className="text-center text-sm text-slate-500">
        Ще немає акаунта?{' '}
        <Link href="/register" className="font-medium text-indigo-600 hover:text-indigo-700 hover:underline">
          Зареєструватися
        </Link>
      </p>
    </form>
  )
}
