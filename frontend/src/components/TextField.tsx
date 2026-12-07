import { useId, useState, type ComponentType, type InputHTMLAttributes, type ReactNode, type SVGProps } from 'react'
import { AlertIcon, EyeIcon, EyeOffIcon } from './icons'

type Props = Omit<InputHTMLAttributes<HTMLInputElement>, 'id'> & {
  label: string
  icon: ComponentType<SVGProps<SVGSVGElement>>
  error?: string
  hint?: ReactNode
}

export function TextField({ label, icon: Icon, error, hint, type = 'text', ...inputProps }: Props) {
  const id = useId()
  const [revealed, setRevealed] = useState(false)
  const isPassword = type === 'password'
  const describedBy = error ? `${id}-error` : hint ? `${id}-hint` : undefined

  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium text-slate-700">
        {label}
      </label>
      <div className="group relative">
        <Icon
          className={`pointer-events-none absolute top-1/2 left-3.5 size-5 -translate-y-1/2 transition-colors ${
            error ? 'text-rose-400' : 'text-slate-400 group-focus-within:text-indigo-500'
          }`}
        />
        <input
          id={id}
          type={isPassword && revealed ? 'text' : type}
          aria-invalid={!!error}
          aria-describedby={describedBy}
          className={`block w-full rounded-xl border bg-white/80 py-3 pl-11 text-[15px] text-slate-900 shadow-sm transition outline-none placeholder:text-slate-400 focus:bg-white focus:ring-4 ${
            isPassword ? 'pr-11' : 'pr-3.5'
          } ${
            error
              ? 'border-rose-300 focus:border-rose-400 focus:ring-rose-100'
              : 'border-slate-200 hover:border-slate-300 focus:border-indigo-400 focus:ring-indigo-100'
          }`}
          {...inputProps}
        />
        {isPassword && (
          <button
            type="button"
            onClick={() => setRevealed((v) => !v)}
            className="absolute top-1/2 right-2 -translate-y-1/2 rounded-lg p-1.5 text-slate-400 transition hover:bg-slate-100 hover:text-slate-600 focus-visible:ring-2 focus-visible:ring-indigo-300 focus-visible:outline-none"
            aria-label={revealed ? 'Сховати пароль' : 'Показати пароль'}
          >
            {revealed ? <EyeOffIcon className="size-5" /> : <EyeIcon className="size-5" />}
          </button>
        )}
      </div>
      {error ? (
        <p id={`${id}-error`} className="animate-fade-up mt-1.5 flex items-center gap-1.5 text-sm text-rose-600">
          <AlertIcon className="size-4 shrink-0" />
          {error}
        </p>
      ) : (
        hint && (
          <div id={`${id}-hint`} className="mt-1.5">
            {hint}
          </div>
        )
      )}
    </div>
  )
}
