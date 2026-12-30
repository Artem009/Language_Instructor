import { useEffect, useState, type FormEvent } from 'react'
import { AlertIcon, LockIcon, MailIcon, SpinnerIcon, UserIcon } from '../../components/icons'
import { SelectField } from '../../components/SelectField'
import { TextField } from '../../components/TextField'
import { ApiError, NetworkError, type ValidationIssue } from '../../lib/api'
import { Link } from '../../components/Link'
import { setToken, setWelcome } from '../../lib/auth'
import { navigate } from '../../lib/router'
import { ALL_KINDS, allChecked, CONSENTS_OUTDATED, isConsentsOutdated, toAccept, type CheckedBoxes } from '../consents/api'
import { ConsentCheckboxes } from '../consents/ConsentCheckboxes'
import { getLanguages, LEVELS, type Language } from '../profile/api'
import { register, type Level } from './api'
import { PasswordStrength } from './PasswordStrength'
import { LIMITS, SAME_LANGUAGES, validateAll, validateField, validateLanguages, type FieldErrors, type TextValues } from './validation'

type Field = keyof TextValues
type Languages = { target_language: string; native_language: string }
type LanguagesLoad = { status: 'loading' } | { status: 'error' } | { status: 'ready'; languages: Language[] }

const EMPTY: TextValues = { name: '', email: '', password: '' }
// Інтерфейс українською, тож рідною пропонуємо українську (якщо її можна обрати).
const DEFAULT_NATIVE = 'uk'
const DEFAULT_LEVEL: Level = 'B1'

export function RegisterForm() {
  const [values, setValues] = useState<TextValues>(EMPTY)
  const [languages, setLanguages] = useState<Languages>({ target_language: '', native_language: '' })
  const [level, setLevel] = useState<Level>(DEFAULT_LEVEL)
  const [load, setLoad] = useState<LanguagesLoad>({ status: 'loading' })
  const [attempt, setAttempt] = useState(0)
  const [errors, setErrors] = useState<FieldErrors>({})
  const [touched, setTouched] = useState<Partial<Record<Field, boolean>>>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [consents, setConsents] = useState<CheckedBoxes>({})
  const [showConsentErrors, setShowConsentErrors] = useState(false)

  useEffect(() => {
    let cancelled = false
    getLanguages()
      .then((list) => {
        if (cancelled) return
        setLoad({ status: 'ready', languages: list })
        // Після повторного завантаження прибираємо вибір, якого вже немає у списку.
        const targets = list.filter((l) => l.can_target).map((l) => l.code)
        const natives = list.filter((l) => l.can_native).map((l) => l.code)
        setLanguages((v) => ({
          target_language: targets.includes(v.target_language) ? v.target_language : '',
          native_language: [v.native_language, DEFAULT_NATIVE].find((c) => natives.includes(c)) ?? '',
        }))
      })
      .catch(() => !cancelled && setLoad({ status: 'error' }))
    return () => {
      cancelled = true
    }
  }, [attempt])

  function reloadLanguages() {
    setLoad({ status: 'loading' })
    setAttempt((n) => n + 1)
  }

  const updateLanguage = (field: keyof Languages) => (code: string) => {
    const next = { ...languages, [field]: code }
    setLanguages(next)
    // Однакові мови видно одразу, а «Оберіть мову» лише після відправки.
    const same = next.target_language !== '' && next.target_language === next.native_language
    setErrors((errs) => ({
      ...errs,
      [field]: undefined,
      target_language: same ? SAME_LANGUAGES : errs.target_language === SAME_LANGUAGES || field === 'target_language' ? undefined : errs.target_language,
    }))
  }

  const update = (field: Field) => (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value
    setValues((v) => ({ ...v, [field]: value }))
    // Після першої взаємодії з полем перевіряємо його «на льоту».
    if (touched[field]) setErrors((errs) => ({ ...errs, [field]: validateField(field, value) }))
  }

  const blur = (field: Field) => () => {
    // Порожнє поле не підсвічуємо при втраті фокусу: інакше форма «стрибає» під курсором,
    // і клік по посиланню під нею промахується. Порожні поля перевіримо при відправці.
    if (!values[field] && !touched[field]) return
    setTouched((t) => ({ ...t, [field]: true }))
    setErrors((errs) => ({ ...errs, [field]: validateField(field, values[field]) }))
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setFormError(null)

    const clientErrors: FieldErrors = {
      ...validateAll(values),
      // Поки списку мов немає, обрати нічого: про це каже блок під списками.
      ...(load.status === 'ready' ? validateLanguages(languages.target_language, languages.native_language) : {}),
    }
    setTouched({ name: true, email: true, password: true })
    setErrors(clientErrors)
    setShowConsentErrors(true)
    if (Object.keys(clientErrors).length || !allChecked(ALL_KINDS, consents) || load.status !== 'ready') return

    setSubmitting(true)
    try {
      const { user, access_token } = await register({
        ...values,
        ...languages,
        level,
        name: values.name.trim(),
        email: values.email.trim(),
        consents: toAccept(ALL_KINDS),
      })
      // Одразу авторизовані: зберігаємо токен, вітання покаже дашборд (один раз).
      setWelcome(user.name)
      setToken(access_token)
      navigate('/', { replace: true })
      return
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        setErrors({ email: 'Цей email уже зареєстрований' })
      } else if (isConsentsOutdated(err)) {
        setFormError(CONSENTS_OUTDATED)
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
      } else if (err instanceof ApiError && err.status === 422 && typeof err.detail === 'string') {
        setErrors({ target_language: SAME_LANGUAGES })
      } else if (err instanceof ApiError && err.status === 422) {
        // Мову прибрали зі списку, поки форма була відкрита: {message, field, code}.
        const field = (err.detail as { field?: string } | null)?.field
        if (field === 'target_language' || field === 'native_language') {
          setErrors({ [field]: 'Цю мову зараз не можна обрати' })
          reloadLanguages()
        } else {
          setFormError('Перевірте введені дані')
        }
      } else if (err instanceof NetworkError) {
        setFormError('Не вдається зв’язатися із сервером. Перевірте, чи запущений бекенд.')
      } else {
        setFormError('Щось пішло не так. Спробуйте ще раз за хвилину.')
      }
    } finally {
      setSubmitting(false)
    }
  }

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

      <div className="grid gap-5 sm:grid-cols-2">
        <SelectField
          label="Вивчаю"
          name="target_language"
          value={languages.target_language}
          onChange={updateLanguage('target_language')}
          error={errors.target_language}
          disabled={submitting || load.status !== 'ready'}
        >
          <option value="" disabled>
            {load.status === 'loading' ? 'Завантажую…' : 'Оберіть мову'}
          </option>
          {load.status === 'ready' &&
            load.languages
              .filter((l) => l.can_target)
              .map((l) => (
                <option key={l.code} value={l.code}>
                  {l.name_native}
                </option>
              ))}
        </SelectField>
        <SelectField
          label="Рідна мова"
          name="native_language"
          value={languages.native_language}
          onChange={updateLanguage('native_language')}
          error={errors.native_language}
          disabled={submitting || load.status !== 'ready'}
        >
          <option value="" disabled>
            {load.status === 'loading' ? 'Завантажую…' : 'Оберіть мову'}
          </option>
          {load.status === 'ready' &&
            load.languages
              .filter((l) => l.can_native)
              .map((l) => (
                <option key={l.code} value={l.code}>
                  {l.name_native}
                </option>
              ))}
        </SelectField>
      </div>
      {load.status === 'error' && (
        <p role="alert" className="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-rose-600">
          <AlertIcon className="size-4 shrink-0" />
          Не вдалося завантажити мови.
          <button type="button" onClick={reloadLanguages} className="font-medium text-indigo-600 hover:text-indigo-700 hover:underline">
            Спробувати ще раз
          </button>
        </p>
      )}
      <SelectField
        label="Рівень"
        name="level"
        hint="Мови й рівень можна змінити потім у профілі."
        value={level}
        onChange={(v) => setLevel(v as Level)}
        disabled={submitting}
      >
        {LEVELS.map((l) => (
          <option key={l.value} value={l.value}>
            {l.label}
          </option>
        ))}
      </SelectField>

      <ConsentCheckboxes kinds={ALL_KINDS} checked={consents} onChange={setConsents} showErrors={showConsentErrors} disabled={submitting} />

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
        <Link href="/login" className="font-medium text-indigo-600 hover:text-indigo-700 hover:underline">
          Увійти
        </Link>
      </p>
    </form>
  )
}
