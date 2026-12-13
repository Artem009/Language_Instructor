import { useMemo } from 'react'
import { sentenceAt, tokenize } from './tokenize'

// Слово, яке натиснули в режимі читання, разом із реченням (контекстом).
export type PickedWord = { messageId: number; start: number; word: string; sentence: string }

// Текст повідомлення, де кожне слово латиницею є кнопкою з великою зоною дотику.
export function ReadableText({
  messageId,
  text,
  mine,
  picked,
  onPick,
}: {
  messageId: number
  text: string
  mine: boolean
  picked: PickedWord | null
  onPick: (word: PickedWord) => void
}) {
  const tokens = useMemo(() => tokenize(text), [text])
  return (
    <>
      {tokens.map((t, i) => {
        if (t.kind === 'text' || !t.tappable) return <span key={i}>{t.text}</span>
        const active = picked?.messageId === messageId && picked.start === t.start
        const pick = () =>
          onPick({ messageId, start: t.start, word: t.text, sentence: sentenceAt(text, t.start) })
        return (
          // span, а не <button>: браузер робить кнопку inline-block, і її padding розсуває рядки.
          // У inline-елемента вертикальний padding лише збільшує зону дотику під палець.
          <span
            key={i}
            role="button"
            tabIndex={0}
            data-word
            aria-pressed={active}
            onClick={pick}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault()
                pick()
              }
            }}
            className={`-mx-0.5 cursor-pointer rounded-md px-0.5 py-2 transition-colors select-none focus-visible:outline-2 focus-visible:outline-offset-1 ${
              mine
                ? active
                  ? 'bg-white text-indigo-700'
                  : 'focus-visible:outline-white active:bg-white/25'
                : active
                  ? 'bg-amber-200 text-slate-900'
                  : 'focus-visible:outline-indigo-400 active:bg-indigo-100'
            }`}
          >
            {t.text}
          </span>
        )
      })}
    </>
  )
}
