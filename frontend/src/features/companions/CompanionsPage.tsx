import { useEffect, useId, useState, type FormEvent } from 'react'
import {
  AlertIcon,
  ArrowLeftIcon,
  CheckIcon,
  PencilIcon,
  PlayIcon,
  PlusIcon,
  SpinnerIcon,
  StopIcon,
  TrashIcon,
} from '../../components/icons'
import { Link } from '../../components/Link'
import {
  activateCompanion,
  companionErrorText,
  createCompanion,
  DEFAULT_NAMES,
  deleteCompanion,
  GENDER_LABELS,
  INTONATION_MAX,
  listCompanions,
  listPersonalities,
  listVoices,
  NAME_MAX,
  nameError,
  normalizeName,
  updateCompanion,
  type Companion,
  type CompanionInput,
  type Gender,
  type Personality,
  type Voice,
} from './api'
import { useVoicePreview } from './useVoicePreview'

type Data = { companions: Companion[]; personalities: Personality[]; voices: Voice[] }
type Load = { status: 'loading' } | { status: 'error'; text: string } | { status: 'ready'; data: Data }
// Що відкрито в конструкторі: нічого, новий персонаж або редагування наявного.
type Editing = null | { mode: 'new' } | { mode: 'edit'; companion: Companion }

// Голоси за замовчуванням, як на сервері (DEFAULT_VOICES).
const DEFAULT_VOICES: Record<Gender, string> = { female: 'Leda', male: 'Achird' }

const AVATAR_COLORS: Record<Gender, string> = {
  female: 'from-fuchsia-500 to-rose-400',
  male: 'from-sky-500 to-indigo-500',
}

// Сторінка «Персонажі»: список персонажів (один активний) і конструктор створення/редагування.
export function CompanionsPage() {
  const [load, setLoad] = useState<Load>({ status: 'loading' })
  const [attempt, setAttempt] = useState(0)
  const [editing, setEditing] = useState<Editing>(null)

  useEffect(() => {
    let cancelled = false
    Promise.all([listCompanions(), listPersonalities(), listVoices()])
      .then(([companions, personalities, voices]) => {
        if (!cancelled) setLoad({ status: 'ready', data: { companions, personalities, voices } })
      })
      .catch((err) => !cancelled && setLoad({ status: 'error', text: companionErrorText(err) }))
    return () => {
      cancelled = true
    }
  }, [attempt])

  function setCompanions(update: (list: Companion[]) => Companion[]) {
    setLoad((l) => (l.status === 'ready' ? { ...l, data: { ...l.data, companions: update(l.data.companions) } } : l))
  }

  function onSaved(saved: Companion, isNew: boolean) {
    setCompanions((list) => (isNew ? [...list, saved] : list.map((c) => (c.id === saved.id ? saved : c))))
    setEditing(null)
  }

  return (
    <>
      <header className="flex h-16 shrink-0 items-center gap-2 border-b border-slate-200/80 bg-white/80 px-3 backdrop-blur sm:px-6">
        {editing ? (
          <button
            type="button"
            onClick={() => setEditing(null)}
            aria-label="До списку персонажів"
            className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 lg:hidden"
          >
            <ArrowLeftIcon className="size-5" />
          </button>
        ) : (
          <Link href="/" aria-label="До списку чатів" className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 md:hidden">
            <ArrowLeftIcon className="size-5" />
          </Link>
        )}
        <h1 className="flex-1 text-[17px] font-semibold tracking-tight text-slate-900">Персонажі</h1>
        {load.status === 'ready' && editing?.mode !== 'new' && (
          <button
            type="button"
            onClick={() => setEditing({ mode: 'new' })}
            className="flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-indigo-600 via-violet-600 to-fuchsia-600 px-3.5 py-2 text-sm font-semibold text-white shadow-md shadow-indigo-500/20 transition hover:brightness-110 focus-visible:ring-4 focus-visible:ring-indigo-200 focus-visible:outline-none active:scale-[0.99]"
          >
            <PlusIcon className="size-4" />
            <span>Новий</span>
            <span className="hidden sm:inline">персонаж</span>
          </button>
        )}
      </header>

      <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain bg-slate-50 px-4 py-6 sm:px-8">
        {load.status === 'loading' && (
          <p className="flex items-center gap-2 py-6 text-slate-500">
            <SpinnerIcon className="size-5 animate-spin" /> Завантажую персонажів…
          </p>
        )}

        {load.status === 'error' && (
          <div className="mx-auto max-w-xl rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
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
          <div
            className={`mx-auto grid grid-cols-1 gap-6 ${
              editing ? 'max-w-6xl lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]' : 'max-w-2xl'
            }`}
          >
            <section className={`min-w-0 ${editing ? 'hidden lg:block' : ''}`}>
              <p className="mb-4 text-sm text-slate-500">
                Персонаж відповідає в усіх ваших чатах. Активний лише один: перемикайте під настрій.
              </p>
              <ul className="space-y-3">
                {load.data.companions.map((c) => (
                  <CompanionCard
                    key={c.id}
                    companion={c}
                    personality={load.data.personalities.find((p) => p.id === c.personality_id)}
                    canDelete={load.data.companions.length > 1}
                    selected={editing?.mode === 'edit' && editing.companion.id === c.id}
                    onEdit={() => setEditing({ mode: 'edit', companion: c })}
                    onActivated={(active) =>
                      setCompanions((list) => list.map((x) => ({ ...x, is_active: x.id === active.id })))
                    }
                    onDeleted={() => {
                      if (editing?.mode === 'edit' && editing.companion.id === c.id) setEditing(null)
                      // Видалили активного: сервер зробив активним найновішого, перечитуємо список.
                      if (c.is_active) listCompanions().then((list) => setCompanions(() => list)).catch(() => {})
                      else setCompanions((list) => list.filter((x) => x.id !== c.id))
                    }}
                  />
                ))}
              </ul>
            </section>

            {editing && (
              <CompanionEditor
                key={editing.mode === 'edit' ? editing.companion.id : 'new'}
                companion={editing.mode === 'edit' ? editing.companion : null}
                personalities={load.data.personalities}
                voices={load.data.voices}
                onCancel={() => setEditing(null)}
                onSaved={(saved) => onSaved(saved, editing.mode === 'new')}
              />
            )}
          </div>
        )}
      </div>
    </>
  )
}

function Avatar({ name, gender, size = 'size-12 text-lg' }: { name: string; gender: Gender; size?: string }) {
  return (
    <div
      className={`flex shrink-0 items-center justify-center rounded-full bg-gradient-to-br font-semibold text-white ${AVATAR_COLORS[gender]} ${size}`}
    >
      {name.trim().charAt(0).toUpperCase() || '?'}
    </div>
  )
}

function CompanionCard({
  companion: c,
  personality,
  canDelete,
  selected,
  onEdit,
  onActivated,
  onDeleted,
}: {
  companion: Companion
  personality: Personality | undefined
  canDelete: boolean
  selected: boolean
  onEdit: () => void
  onActivated: (c: Companion) => void
  onDeleted: () => void
}) {
  const [busy, setBusy] = useState<'activate' | 'delete' | null>(null)
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function activate() {
    setBusy('activate')
    setError(null)
    try {
      onActivated(await activateCompanion(c.id))
    } catch (err) {
      setError(companionErrorText(err))
    } finally {
      setBusy(null)
    }
  }

  async function remove() {
    setBusy('delete')
    setError(null)
    try {
      await deleteCompanion(c.id)
      onDeleted()
    } catch (err) {
      setError(companionErrorText(err))
      setBusy(null)
      setConfirmDelete(false)
    }
  }

  return (
    <li
      className={`rounded-2xl border bg-white p-4 shadow-sm transition ${
        selected ? 'border-indigo-300 ring-4 ring-indigo-100' : c.is_active ? 'border-indigo-200' : 'border-slate-200'
      }`}
    >
      <div className="flex items-start gap-3">
        <Avatar name={c.name} gender={c.gender} />
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <p className="truncate text-base font-semibold text-slate-900">{c.name}</p>
            {c.is_active && (
              <span className="flex items-center gap-1 rounded-full bg-indigo-50 px-2 py-0.5 text-xs font-semibold text-indigo-700">
                <CheckIcon className="size-3.5" /> Активний
              </span>
            )}
          </div>
          <p className="mt-0.5 truncate text-sm text-slate-500">
            {GENDER_LABELS[c.gender]} · голос {c.voice} · {personality?.name ?? 'характер'}
          </p>
        </div>
        <div className="flex shrink-0 items-center gap-1">
          <button
            type="button"
            onClick={onEdit}
            aria-label={`Редагувати ${c.name}`}
            className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 hover:text-slate-700"
          >
            <PencilIcon className="size-[18px]" />
          </button>
          {canDelete && (
            <button
              type="button"
              onClick={() => setConfirmDelete(true)}
              aria-label={`Видалити ${c.name}`}
              className="rounded-lg p-2 text-slate-500 transition hover:bg-rose-50 hover:text-rose-600"
            >
              <TrashIcon className="size-[18px]" />
            </button>
          )}
        </div>
      </div>

      {confirmDelete ? (
        <div className="mt-3 flex flex-wrap items-center gap-2 rounded-xl bg-rose-50 px-3 py-2.5 text-sm text-rose-800">
          <span className="flex-1">
            Видалити {c.name}?{c.is_active && ' Активним стане найновіший з решти.'}
          </span>
          <button
            type="button"
            onClick={remove}
            disabled={busy === 'delete'}
            className="flex items-center gap-1.5 rounded-lg bg-rose-600 px-3 py-1.5 font-semibold text-white transition hover:bg-rose-700 disabled:opacity-60"
          >
            {busy === 'delete' && <SpinnerIcon className="size-4 animate-spin" />}
            Видалити
          </button>
          <button
            type="button"
            onClick={() => setConfirmDelete(false)}
            className="rounded-lg px-3 py-1.5 font-medium text-rose-800 transition hover:bg-rose-100"
          >
            Скасувати
          </button>
        </div>
      ) : (
        !c.is_active && (
          <button
            type="button"
            onClick={activate}
            disabled={busy === 'activate'}
            className="mt-3 flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:border-indigo-200 hover:bg-indigo-50 hover:text-indigo-700 disabled:opacity-60"
          >
            {busy === 'activate' && <SpinnerIcon className="size-4 animate-spin" />}
            Зробити активним
          </button>
        )
      )}

      {error && (
        <p role="alert" className="mt-3 flex items-center gap-2 text-sm text-rose-700">
          <AlertIcon className="size-4 shrink-0" /> {error}
        </p>
      )}
    </li>
  )
}

type Form = { name: string; gender: Gender; voice: string; personalityId: number; intonation: string }

function CompanionEditor({
  companion,
  personalities,
  voices,
  onCancel,
  onSaved,
}: {
  companion: Companion | null
  personalities: Personality[]
  voices: Voice[]
  onCancel: () => void
  onSaved: (c: Companion) => void
}) {
  const nameId = useId()
  const intonationId = useId()
  const defaultPersonality = personalities.find((p) => p.code === 'friend') ?? personalities[0]
  const [form, setForm] = useState<Form>(() =>
    companion
      ? {
          name: companion.name,
          gender: companion.gender,
          voice: companion.voice,
          personalityId: companion.personality_id,
          intonation: companion.intonation ?? '',
        }
      : {
          name: '',
          gender: 'female',
          voice: DEFAULT_VOICES.female,
          personalityId: defaultPersonality?.id ?? 0,
          intonation: '',
        },
  )
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const preview = useVoicePreview()

  // Характери для вибору: видимі плюс поточний цього персонажа (навіть прихований).
  const personalityOptions = personalities.filter((p) => p.is_listed || p.id === companion?.personality_id)
  const personality = personalities.find((p) => p.id === form.personalityId)
  // Голоси статі персонажа; поточний голос лишається у списку, навіть якщо прихований.
  const voiceOptions = voices.filter((v) => v.gender === form.gender)
  if (companion && companion.gender === form.gender && !voiceOptions.some((v) => v.code === companion.voice)) {
    voiceOptions.unshift({ code: companion.voice, gender: companion.gender, style: '', is_listed: false })
  }
  const intonation = form.intonation.trim().split(/\s+/).filter(Boolean).join(' ')
  // Чим реально звучатиме персонаж: своя інтонація або інтонація характеру.
  const effectiveIntonation = intonation || personality?.default_intonation || null
  const nameProblem = nameError(form.name)
  const displayName = normalizeName(form.name) || DEFAULT_NAMES[form.gender]

  function update(patch: Partial<Form>) {
    setForm((f) => ({ ...f, ...patch }))
    setError(null)
  }

  function setGender(gender: Gender) {
    if (gender === form.gender) return
    preview.stop()
    // Голос має бути тієї самої статі: беремо голос за замовчуванням.
    update({ gender, voice: DEFAULT_VOICES[gender] })
  }

  function buildInput(): CompanionInput {
    const name = normalizeName(form.name)
    if (!companion) {
      return {
        name: name || null,
        gender: form.gender,
        voice: form.voice,
        personality_id: form.personalityId,
        intonation: intonation || null,
      }
    }
    // Редагування: лише змінені поля (незмінний прихований характер сервер і так прийме).
    const patch: CompanionInput = {}
    if (name && name !== companion.name) patch.name = name
    if (form.gender !== companion.gender) patch.gender = form.gender
    if (form.voice !== companion.voice || form.gender !== companion.gender) patch.voice = form.voice
    if (form.personalityId !== companion.personality_id) patch.personality_id = form.personalityId
    if ((intonation || null) !== companion.intonation) patch.intonation = intonation || null
    return patch
  }

  const patch = buildInput()
  const changed = !companion || Object.keys(patch).length > 0
  const emptyNameOnEdit = !!companion && !normalizeName(form.name)

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    if (!changed || nameProblem || emptyNameOnEdit) return
    preview.stop()
    setSaving(true)
    setError(null)
    try {
      onSaved(companion ? await updateCompanion(companion.id, patch) : await createCompanion(patch))
    } catch (err) {
      setError(companionErrorText(err))
      setSaving(false)
    }
  }

  return (
    <form onSubmit={onSubmit} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
      <div className="flex items-center gap-3">
        <Avatar name={displayName} gender={form.gender} />
        <div className="min-w-0">
          <h2 className="truncate text-base font-semibold text-slate-900">
            {companion ? `Редагування: ${companion.name}` : 'Новий персонаж'}
          </h2>
          <p className="truncate text-sm text-slate-500">
            {displayName} · {GENDER_LABELS[form.gender]} · {form.voice}
          </p>
        </div>
      </div>

      {/* Стать */}
      <fieldset className="mt-6">
        <legend className="mb-1.5 text-sm font-medium text-slate-700">Стать</legend>
        <div className="grid grid-cols-2 gap-2 rounded-xl bg-slate-100 p-1">
          {(['female', 'male'] as const).map((g) => (
            <button
              key={g}
              type="button"
              role="radio"
              aria-checked={form.gender === g}
              onClick={() => setGender(g)}
              className={`rounded-lg px-3 py-2 text-sm font-medium transition ${
                form.gender === g ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              {GENDER_LABELS[g]}
            </button>
          ))}
        </div>
        <p className="mt-1.5 text-xs text-slate-500">Від статі залежать голос і те, як персонаж говорить про себе.</p>
      </fieldset>

      {/* Ім'я */}
      <div className="mt-5">
        <label htmlFor={nameId} className="mb-1.5 block text-sm font-medium text-slate-700">
          Ім’я
        </label>
        <input
          id={nameId}
          value={form.name}
          maxLength={NAME_MAX + 10}
          onChange={(e) => update({ name: e.target.value })}
          placeholder={DEFAULT_NAMES[form.gender]}
          aria-invalid={!!nameProblem || emptyNameOnEdit}
          className={`w-full rounded-xl border bg-white px-3.5 py-3 text-base text-slate-900 shadow-sm transition placeholder:text-slate-400 focus:ring-4 focus:outline-none ${
            nameProblem || emptyNameOnEdit
              ? 'border-rose-300 focus:border-rose-400 focus:ring-rose-100'
              : 'border-slate-200 hover:border-slate-300 focus:border-indigo-400 focus:ring-indigo-100'
          }`}
        />
        <p className={`mt-1.5 text-xs ${nameProblem || emptyNameOnEdit ? 'text-rose-700' : 'text-slate-500'}`}>
          {nameProblem ??
            (emptyNameOnEdit
              ? 'Вкажіть ім’я'
              : companion
                ? 'Ім’я, яким персонаж себе називає.'
                : `Якщо залишити порожнім, буде ${DEFAULT_NAMES[form.gender]}.`)}
        </p>
      </div>

      {/* Голос */}
      <fieldset className="mt-5">
        <legend className="mb-1.5 text-sm font-medium text-slate-700">Голос</legend>
        <p className="mb-2 text-xs text-slate-500">
          Натисніть ▶, щоб послухати голос з обраною інтонацією.
        </p>
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
          {voiceOptions.map((v) => {
            const selected = form.voice === v.code
            const playing = preview.code === v.code
            return (
              <div
                key={v.code}
                className={`flex items-center rounded-xl border transition ${
                  selected ? 'border-indigo-400 bg-indigo-50 ring-2 ring-indigo-100' : 'border-slate-200 bg-white hover:border-slate-300'
                }`}
              >
                <button
                  type="button"
                  role="radio"
                  aria-checked={selected}
                  onClick={() => update({ voice: v.code })}
                  className="min-w-0 flex-1 py-2 pl-3 text-left"
                >
                  <span className={`block truncate text-sm font-medium ${selected ? 'text-indigo-900' : 'text-slate-800'}`}>
                    {v.code}
                  </span>
                  <span className="block truncate text-xs text-slate-500">{v.style || 'поточний'}</span>
                </button>
                <button
                  type="button"
                  onClick={() => (playing ? preview.stop() : preview.play(v.code, effectiveIntonation))}
                  aria-label={playing && preview.status === 'playing' ? `Зупинити ${v.code}` : `Послухати ${v.code}`}
                  className={`mr-1.5 flex size-8 shrink-0 items-center justify-center rounded-full transition ${
                    playing ? 'bg-indigo-600 text-white' : 'text-slate-500 hover:bg-slate-100 hover:text-indigo-600'
                  }`}
                >
                  {playing && preview.status === 'loading' ? (
                    <SpinnerIcon className="size-4 animate-spin" />
                  ) : playing ? (
                    <StopIcon className="size-4" />
                  ) : (
                    <PlayIcon className="size-4" />
                  )}
                </button>
              </div>
            )
          })}
        </div>
        {preview.error && (
          <p role="alert" className="mt-2 flex items-center gap-2 text-sm text-rose-700">
            <AlertIcon className="size-4 shrink-0" /> {preview.error}
          </p>
        )}
      </fieldset>

      {/* Характер */}
      <fieldset className="mt-5">
        <legend className="mb-1.5 text-sm font-medium text-slate-700">Характер</legend>
        <div className="space-y-2">
          {personalityOptions.map((p) => {
            const selected = form.personalityId === p.id
            return (
              <button
                key={p.id}
                type="button"
                role="radio"
                aria-checked={selected}
                onClick={() => update({ personalityId: p.id })}
                className={`block w-full rounded-xl border px-3.5 py-3 text-left transition ${
                  selected ? 'border-indigo-400 bg-indigo-50 ring-2 ring-indigo-100' : 'border-slate-200 bg-white hover:border-slate-300'
                }`}
              >
                <span className="flex items-center gap-2">
                  <span className={`text-sm font-semibold ${selected ? 'text-indigo-900' : 'text-slate-800'}`}>{p.name}</span>
                  {!p.is_listed && (
                    <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-500">особистий</span>
                  )}
                </span>
                <span className="mt-0.5 block text-sm text-slate-500">{p.description}</span>
              </button>
            )
          })}
        </div>
      </fieldset>

      {/* Інтонація */}
      <div className="mt-5">
        <label htmlFor={intonationId} className="mb-1.5 block text-sm font-medium text-slate-700">
          Інтонація <span className="font-normal text-slate-400">(англійською)</span>
        </label>
        <textarea
          id={intonationId}
          rows={3}
          maxLength={INTONATION_MAX}
          value={form.intonation}
          onChange={(e) => update({ intonation: e.target.value })}
          placeholder={personality?.default_intonation}
          className="w-full resize-y rounded-xl border border-slate-200 bg-white px-3.5 py-3 text-base text-slate-900 shadow-sm transition placeholder:text-slate-400 hover:border-slate-300 focus:border-indigo-400 focus:ring-4 focus:ring-indigo-100 focus:outline-none"
        />
        <div className="mt-1.5 flex items-start justify-between gap-3 text-xs text-slate-500">
          <p>
            Тон, темп, емоція, напр. «Calm and slow, with a soft smile». Порожньо: інтонація характеру
            {personality ? ` «${personality.name}»` : ''}.
          </p>
          {form.intonation && (
            <button
              type="button"
              onClick={() => update({ intonation: '' })}
              className="shrink-0 font-medium text-indigo-600 hover:text-indigo-700"
            >
              Скинути
            </button>
          )}
        </div>
      </div>

      {error && (
        <p role="alert" className="mt-5 flex items-center gap-2 text-sm text-rose-700">
          <AlertIcon className="size-4 shrink-0" /> {error}
        </p>
      )}

      <div className="mt-6 flex flex-wrap items-center gap-3">
        <button
          type="submit"
          disabled={!changed || !!nameProblem || emptyNameOnEdit || saving}
          className="flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-indigo-600 via-violet-600 to-fuchsia-600 px-5 py-2.5 text-sm font-semibold text-white shadow-md shadow-indigo-500/20 transition hover:brightness-110 focus-visible:ring-4 focus-visible:ring-indigo-200 focus-visible:outline-none active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-50 disabled:shadow-none disabled:hover:brightness-100"
        >
          {saving && <SpinnerIcon className="size-4 animate-spin" />}
          {companion ? 'Зберегти' : 'Створити'}
        </button>
        <button
          type="button"
          onClick={() => {
            preview.stop()
            onCancel()
          }}
          className="rounded-xl px-4 py-2.5 text-sm font-medium text-slate-600 transition hover:bg-slate-100"
        >
          Скасувати
        </button>
      </div>
    </form>
  )
}
