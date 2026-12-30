import { useId, type ReactNode } from 'react'
import { AlertIcon } from '../../components/icons'
import { allChecked, boxesFor, type Box, type CheckedBoxes, type ConsentKind } from './api'

function DocLink({ href, children }: { href: string; children: ReactNode }) {
  // Нова вкладка, щоб не втратити заповнену форму.
  return (
    <a href={href} target="_blank" rel="noreferrer" className="font-medium text-indigo-600 underline-offset-2 hover:text-indigo-700 hover:underline">
      {children}
    </a>
  )
}

// Змінюєте формулювання adult чи ai по суті: підніміть версію в api.ts і в documents.py бекенду.
const LABELS: Record<Box, ReactNode> = {
  adult: 'Мені виповнилося 18 років',
  documents: (
    <>
      Приймаю <DocLink href="/terms">умови користування</DocLink> й підтверджую ознайомлення з{' '}
      <DocLink href="/privacy">політикою конфіденційності</DocLink>
    </>
  ),
  // Чутливі дані названі прямо: політика спирається на явну згоду щодо них (ст. 9(2)(a) GDPR).
  ai: 'Погоджуюся, що мої повідомлення й голос, зокрема чутливі дані, якщо я сам(-а) про них розповім, обробляють AI-сервіси Anthropic, OpenAI та Google',
}

type Props = {
  // Які згоди потрібні: показуємо лише їхні галочки
  kinds: ConsentKind[]
  checked: CheckedBoxes
  onChange: (checked: CheckedBoxes) => void
  // Після спроби відправити підсвічуємо порожні
  showErrors: boolean
  disabled?: boolean
}

// Галочки згод: завжди порожні спочатку, людина ставить їх сама.
export function ConsentCheckboxes({ kinds, checked, onChange, showErrors, disabled }: Props) {
  const id = useId()
  const hasError = showErrors && !allChecked(kinds, checked)

  return (
    <fieldset disabled={disabled}>
      <legend className="sr-only">Згоди</legend>
      <div className="space-y-1">
        {boxesFor(kinds).map((box) => {
          const invalid = showErrors && !checked[box]
          return (
            <label
              key={box}
              className={`-mx-2 flex cursor-pointer items-start gap-3 rounded-xl px-2 py-2 text-sm leading-relaxed transition ${
                invalid ? 'bg-rose-50 text-rose-800' : 'text-slate-600 hover:bg-slate-100/70'
              }`}
            >
              <input
                type="checkbox"
                name={`consent-${box}`}
                checked={!!checked[box]}
                onChange={(e) => onChange({ ...checked, [box]: e.target.checked })}
                required
                aria-invalid={invalid}
                aria-describedby={invalid ? `${id}-error` : undefined}
                className="mt-0.5 size-5 shrink-0 cursor-pointer rounded accent-indigo-600"
              />
              <span className="min-w-0">{LABELS[box]}</span>
            </label>
          )
        })}
      </div>
      {hasError && (
        <p id={`${id}-error`} role="alert" className="animate-fade-up mt-1.5 flex items-center gap-1.5 text-sm text-rose-600">
          <AlertIcon className="size-4 shrink-0" />
          Щоб продовжити, поставте всі галочки
        </p>
      )}
    </fieldset>
  )
}
