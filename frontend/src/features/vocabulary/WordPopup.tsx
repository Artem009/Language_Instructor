import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { AlertIcon, CheckIcon, CloseIcon, PlusIcon, SpinnerIcon } from '../../components/icons'
import { Link } from '../../components/Link'
import { limitReached } from '../plans/api'
import { addWord, existingWord, isNotTargetLanguage, lookupWord, vocabularyErrorText, type VocabularyWord } from './api'
import type { PickedWord } from './ReadableText'

type View =
  | { status: 'loading' }
  | { status: 'missing' }
  | { status: 'adding' }
  // added: щойно додали; known: було раніше (знайшли або сервер відповів 409)
  | { status: 'added' | 'known'; word: VocabularyWord }
  // retry null: повтор не допоможе (слово не з мови, яку вивчаєш)
  // plans: ліміт словника, показуємо посилання на тарифи
  | { status: 'error'; text: string; retry: 'lookup' | 'add' | null; plans?: boolean }

const STATE_LABEL: Record<VocabularyWord['state'], string> = {
  1: 'Вивчається',
  2: 'На повтореннях',
  3: 'Вчиться знову',
}

// Попап натиснутого слова: є воно в словнику чи ні, і кнопка «Додати».
// На телефоні виїжджає знизу, на десктопі висить над полем вводу.
export function WordPopup({ picked, onClose }: { picked: PickedWord; onClose: () => void }) {
  const [view, setView] = useState<View>({ status: 'loading' })
  const [attempt, setAttempt] = useState(0)
  const ref = useRef<HTMLDivElement>(null)

  // ===== Якщо попап закрив натиснуте слово, прокручуємо стрічку, щоб слово було над ним =====
  useLayoutEffect(() => {
    const word = document.querySelector<HTMLElement>('[data-word][aria-pressed="true"]')
    const sheet = ref.current
    const scroller = word?.closest<HTMLElement>('.overflow-y-auto')
    if (!word || !sheet || !scroller) return
    // +48: запас з урахуванням анімації появи (попап ще зсунутий вниз на 24 px).
    const overlap = word.getBoundingClientRect().bottom - sheet.getBoundingClientRect().top + 48
    if (overlap > 0) scroller.scrollBy({ top: overlap, behavior: 'smooth' })
  }, [])

  // ===== Чи є слово в словнику =====
  useEffect(() => {
    let cancelled = false
    lookupWord(picked.word)
      .then((word) => {
        if (!cancelled) setView(word ? { status: 'known', word } : { status: 'missing' })
      })
      .catch((err) => {
        if (!cancelled) setView({ status: 'error', text: vocabularyErrorText(err), retry: 'lookup' })
      })
    return () => {
      cancelled = true
    }
  }, [picked.word, attempt])

  // ===== Закрити: Esc або дотик поза попапом (але не по іншому слову: воно відкриє своє) =====
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    const onPointer = (e: PointerEvent) => {
      const target = e.target as Element
      if (ref.current?.contains(target) || target.closest('[data-word]')) return
      onClose()
    }
    document.addEventListener('keydown', onKey)
    document.addEventListener('pointerdown', onPointer)
    return () => {
      document.removeEventListener('keydown', onKey)
      document.removeEventListener('pointerdown', onPointer)
    }
  }, [onClose])

  async function add() {
    setView({ status: 'adding' })
    try {
      const word = await addWord(picked.word, picked.sentence || null)
      setView({ status: 'added', word })
    } catch (err) {
      const existing = existingWord(err)
      setView(
        existing
          ? { status: 'known', word: existing }
          : {
              status: 'error',
              text: vocabularyErrorText(err),
              retry: isNotTargetLanguage(err) || limitReached(err) ? null : 'add',
              plans: !!limitReached(err),
            },
      )
    }
  }

  const word = view.status === 'added' || view.status === 'known' ? view.word : null
  // Базова форма, якщо вона інша за натиснуте слово (running -> run).
  const baseForm = word && word.word.toLowerCase() !== picked.word.toLowerCase() ? word.word : null

  return (
    <div
      ref={ref}
      role="dialog"
      aria-label={`Слово ${picked.word}`}
      className="animate-sheet-up fixed inset-x-0 bottom-0 z-40 rounded-t-3xl border-t border-slate-200 bg-white px-5 pt-3 pb-[max(1.25rem,env(safe-area-inset-bottom))] shadow-[0_-12px_40px_-12px_rgba(15,23,42,0.25)] sm:absolute sm:inset-x-auto sm:bottom-24 sm:left-1/2 sm:w-[26rem] sm:-translate-x-1/2 sm:rounded-3xl sm:border sm:pb-5"
    >
      <div aria-hidden className="mx-auto mb-3 h-1.5 w-10 rounded-full bg-slate-200 sm:hidden" />
      <div className="flex items-start gap-3">
        <div className="min-w-0 flex-1">
          <p className="truncate text-2xl font-semibold tracking-tight text-slate-900">{picked.word}</p>
          {baseForm && <p className="mt-0.5 text-sm text-slate-500">базова форма: <span className="font-medium text-slate-700">{baseForm}</span></p>}
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Закрити"
          className="-mt-1 -mr-2 rounded-xl p-2.5 text-slate-400 transition hover:bg-slate-100 hover:text-slate-600"
        >
          <CloseIcon className="size-5" />
        </button>
      </div>

      <div className="mt-3 min-h-[4.5rem]" aria-live="polite">
        {view.status === 'loading' && (
          <p className="flex items-center gap-2 py-3 text-slate-500">
            <SpinnerIcon className="size-5 animate-spin" /> Шукаю в словнику…
          </p>
        )}

        {view.status === 'missing' && (
          <>
            <p className="text-slate-600">Цього слова ще немає у вашому словнику.</p>
            <button
              type="button"
              onClick={add}
              className="mt-3 flex w-full items-center justify-center gap-2 rounded-2xl bg-gradient-to-br from-indigo-600 to-fuchsia-600 px-4 py-3.5 text-base font-semibold text-white shadow-md shadow-indigo-500/25 transition active:scale-[0.98]"
            >
              <PlusIcon className="size-5" /> Додати в словник
            </button>
          </>
        )}

        {view.status === 'adding' && (
          <p className="flex items-center gap-2 py-3 text-slate-500">
            <SpinnerIcon className="size-5 animate-spin" /> Перекладаю і додаю…
          </p>
        )}

        {word && (
          <>
            <p className="text-xl font-medium text-indigo-700">{word.translation}</p>
            <p
              className={`mt-3 inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-sm font-medium ${
                view.status === 'added' ? 'bg-emerald-50 text-emerald-700' : 'bg-amber-50 text-amber-800'
              }`}
            >
              <CheckIcon className="size-4" />
              {view.status === 'added' ? 'Додано в словник' : `Уже у словнику · ${STATE_LABEL[word.state]}`}
            </p>
          </>
        )}

        {view.status === 'error' && (
          <>
            <p role="alert" className="flex items-center gap-2 text-rose-700">
              <AlertIcon className="size-5 shrink-0" /> {view.text}
            </p>
            {view.plans && (
              <Link
                href="/plans"
                className="mt-3 block w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-center text-base font-medium text-indigo-700 shadow-sm transition hover:bg-slate-50"
              >
                Переглянути тарифи
              </Link>
            )}
            {view.retry && (
              <button
                type="button"
                onClick={() => {
                  if (view.retry === 'add') {
                    void add()
                    return
                  }
                  setView({ status: 'loading' })
                  setAttempt((n) => n + 1)
                }}
                className="mt-3 w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-base font-medium text-slate-700 shadow-sm transition hover:bg-slate-50"
              >
                Спробувати ще раз
              </button>
            )}
          </>
        )}
      </div>
    </div>
  )
}
