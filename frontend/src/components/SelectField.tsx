import { useId, type ReactNode, type SelectHTMLAttributes } from 'react'
import { AlertIcon, ChevronDownIcon } from './icons'

type Props = Omit<SelectHTMLAttributes<HTMLSelectElement>, 'id' | 'onChange'> & {
  label: string
  error?: string
  hint?: string
  onChange: (value: string) => void
}

// Випадний список з підписом, підказкою і помилкою (як TextField). children: <option>.
// Порожнє значення ('') показується сірим, як placeholder.
export function SelectField({ label, error, hint, value, onChange, children, ...selectProps }: Props & { children: ReactNode }) {
  const id = useId()
  const describedBy = error ? `${id}-error` : hint ? `${id}-hint` : undefined

  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium text-slate-700">
        {label}
      </label>
      <div className="relative">
        <select
          id={id}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          aria-invalid={!!error}
          aria-describedby={describedBy}
          className={`w-full cursor-pointer appearance-none rounded-xl border bg-white px-3.5 py-3 pr-10 text-base shadow-sm transition focus:ring-4 focus:outline-none disabled:cursor-not-allowed disabled:opacity-60 ${
            value === '' ? 'text-slate-400' : 'text-slate-900'
          } ${
            error
              ? 'border-rose-300 focus:border-rose-400 focus:ring-rose-100'
              : 'border-slate-200 hover:border-slate-300 focus:border-indigo-400 focus:ring-indigo-100'
          }`}
          {...selectProps}
        >
          {children}
        </select>
        <ChevronDownIcon className="pointer-events-none absolute top-1/2 right-3.5 size-5 -translate-y-1/2 text-slate-400" />
      </div>
      {error ? (
        <p id={`${id}-error`} className="animate-fade-up mt-1.5 flex items-center gap-1.5 text-sm text-rose-600">
          <AlertIcon className="size-4 shrink-0" />
          {error}
        </p>
      ) : (
        hint && (
          <p id={`${id}-hint`} className="mt-1.5 text-xs text-slate-500">
            {hint}
          </p>
        )
      )}
    </div>
  )
}
