import { useEffect, useState } from 'react'
import { AlertIcon, ArrowLeftIcon, BookIcon, CheckIcon, SpinnerIcon, TrashIcon } from '../../components/icons'
import { Link } from '../../components/Link'
import { deleteWord, listWords, updateWord, vocabularyErrorText, WORDS_PAGE, type VocabularyWord } from './api'

type Filter = 'all' | 'active'

type State =
  | { status: 'loading' }
  | { status: 'error'; text: string }
  | { status: 'ready'; words: VocabularyWord[]; hasMore: boolean }

const STATE_LABEL: Record<VocabularyWord['state'], string> = {
  1: 'Вивчається',
  2: 'На повтореннях',
  3: 'Вчиться знову',
}

const relative = new Intl.RelativeTimeFormat('uk', { numeric: 'auto' })

// «Повторити зараз», «повтор через 3 дні» тощо.
function dueLabel(due: string): string {
  const diffMs = new Date(due).getTime() - Date.now()
  if (diffMs <= 0) return 'Пора повторити'
  const minutes = Math.round(diffMs / 60_000)
  if (minutes < 60) return `Повтор ${relative.format(minutes, 'minute')}`
  const hours = Math.round(minutes / 60)
  if (hours < 24) return `Повтор ${relative.format(hours, 'hour')}`
  return `Повтор ${relative.format(Math.round(hours / 24), 'day')}`
}

// Сторінка словника: усі слова користувача, галочка «Тренувати в розмові», видалення.
export function VocabularyPage() {
  const [filter, setFilter] = useState<Filter>('all')
  const [state, setState] = useState<State>({ status: 'loading' })
  const [attempt, setAttempt] = useState(0)
  const [loadingMore, setLoadingMore] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    listWords({ active: filter === 'active', offset: 0 })
      .then((words) => !cancelled && setState({ status: 'ready', words, hasMore: words.length === WORDS_PAGE }))
      .catch((err) => !cancelled && setState({ status: 'error', text: vocabularyErrorText(err) }))
    return () => {
      cancelled = true
    }
  }, [filter, attempt])

  function changeFilter(next: Filter) {
    if (next === filter) return
    setState({ status: 'loading' })
    setActionError(null)
    setFilter(next)
  }

  async function loadMore() {
    if (state.status !== 'ready') return
    setLoadingMore(true)
    try {
      const more = await listWords({ active: filter === 'active', offset: state.words.length })
      setState({ status: 'ready', words: [...state.words, ...more], hasMore: more.length === WORDS_PAGE })
    } catch (err) {
      setActionError(vocabularyErrorText(err))
    } finally {
      setLoadingMore(false)
    }
  }

  function replace(word: VocabularyWord) {
    setState((s) => (s.status === 'ready' ? { ...s, words: s.words.map((w) => (w.id === word.id ? word : w)) } : s))
  }

  function remove(id: number) {
    setState((s) => (s.status === 'ready' ? { ...s, words: s.words.filter((w) => w.id !== id) } : s))
  }

  // Галочку перемикаємо одразу, а при помилці повертаємо назад.
  async function toggleActive(word: VocabularyWord) {
    setActionError(null)
    const next = { ...word, is_active: !word.is_active }
    replace(next)
    try {
      replace(await updateWord(word.id, { is_active: next.is_active }))
      // У фільтрі «Треную» зняте слово зникає зі списку.
      if (filter === 'active' && !next.is_active) remove(word.id)
    } catch (err) {
      replace(word)
      setActionError(vocabularyErrorText(err))
    }
  }

  async function onDelete(word: VocabularyWord) {
    setActionError(null)
    try {
      await deleteWord(word.id)
      remove(word.id)
    } catch (err) {
      setActionError(vocabularyErrorText(err))
      throw err
    }
  }

  return (
    <>
      <header className="flex h-16 shrink-0 items-center gap-2 border-b border-slate-200/80 bg-white/80 px-3 backdrop-blur sm:px-6">
        <Link href="/" aria-label="До списку чатів" className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 md:hidden">
          <ArrowLeftIcon className="size-5" />
        </Link>
        <h1 className="flex-1 text-[17px] font-semibold tracking-tight text-slate-900">Словник</h1>
      </header>

      <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain bg-slate-50 px-4 py-5 sm:px-8">
        <div className="mx-auto max-w-3xl">
          <div role="tablist" aria-label="Фільтр" className="mb-4 inline-flex rounded-xl border border-slate-200 bg-white p-1 shadow-sm">
            {(
              [
                ['all', 'Усі слова'],
                ['active', 'Треную в розмові'],
              ] as const
            ).map(([value, label]) => (
              <button
                key={value}
                type="button"
                role="tab"
                aria-selected={filter === value}
                onClick={() => changeFilter(value)}
                className={`rounded-lg px-3.5 py-2 text-sm font-medium transition ${
                  filter === value ? 'bg-indigo-600 text-white shadow-sm' : 'text-slate-600 hover:bg-slate-50'
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          {actionError && (
            <p role="alert" className="mb-3 flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">
              <AlertIcon className="size-4 shrink-0" /> {actionError}
            </p>
          )}

          {state.status === 'loading' && (
            <p className="flex items-center gap-2 py-10 text-slate-500">
              <SpinnerIcon className="size-5 animate-spin" /> Завантажую словник…
            </p>
          )}

          {state.status === 'error' && (
            <div className="py-10 text-center">
              <p className="text-slate-600">{state.text}</p>
              <button
                type="button"
                onClick={() => {
                  setState({ status: 'loading' })
                  setAttempt((n) => n + 1)
                }}
                className="mt-3 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50"
              >
                Спробувати ще раз
              </button>
            </div>
          )}

          {state.status === 'ready' && state.words.length === 0 && (
            <div className="flex flex-col items-center py-14 text-center">
              <div className="mb-4 flex size-14 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-100 to-fuchsia-100 text-indigo-600">
                <BookIcon className="size-7" />
              </div>
              {filter === 'active' ? (
                <p className="max-w-xs text-slate-600">Поки немає слів для тренування. Поставте галочку біля слова у вкладці «Усі слова».</p>
              ) : (
                <p className="max-w-xs text-slate-600">
                  Словник порожній. Увімкніть у чаті режим «Aa Читання» і натисніть незнайоме слово, щоб додати його.
                </p>
              )}
            </div>
          )}

          {state.status === 'ready' && state.words.length > 0 && (
            <>
              <ul className="flex flex-col gap-3">
                {state.words.map((w) => (
                  <WordCard key={w.id} word={w} onToggle={() => toggleActive(w)} onDelete={() => onDelete(w)} />
                ))}
              </ul>
              {state.hasMore && (
                <button
                  type="button"
                  onClick={loadMore}
                  disabled={loadingMore}
                  className="mx-auto mt-4 flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-5 py-2.5 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50 disabled:opacity-60"
                >
                  {loadingMore && <SpinnerIcon className="size-4 animate-spin" />}
                  Показати ще
                </button>
              )}
            </>
          )}
        </div>
      </div>
    </>
  )
}

function WordCard({ word, onToggle, onDelete }: { word: VocabularyWord; onToggle: () => void; onDelete: () => Promise<void> }) {
  const [confirming, setConfirming] = useState(false)
  const [deleting, setDeleting] = useState(false)

  async function confirmDelete() {
    setDeleting(true)
    try {
      await onDelete()
    } catch {
      setDeleting(false)
      setConfirming(false)
    }
  }

  return (
    <li className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex items-start gap-3">
        <div className="min-w-0 flex-1">
          <p className="text-lg font-semibold tracking-tight text-slate-900">{word.word}</p>
          <p className="text-[15px] text-indigo-700">{word.translation}</p>
          {word.context && <p className="mt-1.5 line-clamp-2 text-sm text-slate-500 italic">“{word.context}”</p>}
          <p className="mt-2 text-xs text-slate-400">
            {STATE_LABEL[word.state]} · {dueLabel(word.due)}
          </p>
        </div>
        {!confirming && (
          <button
            type="button"
            onClick={() => setConfirming(true)}
            aria-label={`Видалити ${word.word}`}
            className="-mt-1 -mr-1 rounded-xl p-2.5 text-slate-400 transition hover:bg-rose-50 hover:text-rose-600"
          >
            <TrashIcon className="size-5" />
          </button>
        )}
      </div>

      {confirming ? (
        <div className="mt-3 flex items-center gap-2 rounded-xl bg-rose-50 px-3 py-2">
          <p className="flex-1 text-sm text-rose-800">Видалити слово і його історію повторень?</p>
          <button
            type="button"
            onClick={() => setConfirming(false)}
            disabled={deleting}
            className="rounded-lg px-3 py-2 text-sm font-medium text-slate-600 hover:bg-white"
          >
            Ні
          </button>
          <button
            type="button"
            onClick={confirmDelete}
            disabled={deleting}
            className="flex items-center gap-1.5 rounded-lg bg-rose-600 px-3 py-2 text-sm font-semibold text-white hover:bg-rose-700 disabled:opacity-70"
          >
            {deleting && <SpinnerIcon className="size-4 animate-spin" />}
            Видалити
          </button>
        </div>
      ) : (
        <label className="mt-3 flex cursor-pointer items-center gap-3 rounded-xl px-1 py-1.5 select-none">
          <input type="checkbox" checked={word.is_active} onChange={onToggle} className="peer sr-only" />
          <span
            aria-hidden
            className={`flex size-6 shrink-0 items-center justify-center rounded-md border-2 transition peer-focus-visible:ring-4 peer-focus-visible:ring-indigo-200 ${
              word.is_active ? 'border-indigo-600 bg-indigo-600 text-white' : 'border-slate-300 bg-white'
            }`}
          >
            {word.is_active && <CheckIcon className="size-4" strokeWidth={2.5} />}
          </span>
          <span className={`text-sm font-medium ${word.is_active ? 'text-indigo-700' : 'text-slate-600'}`}>Тренувати в розмові</span>
        </label>
      )}
    </li>
  )
}
