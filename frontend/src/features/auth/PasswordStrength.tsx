import { passwordScore } from './validation'

const LEVELS = [
  { label: 'Мінімум 8 символів', color: 'bg-slate-200', text: 'text-slate-500' },
  { label: 'Слабкий', color: 'bg-rose-400', text: 'text-rose-600' },
  { label: 'Так собі', color: 'bg-amber-400', text: 'text-amber-600' },
  { label: 'Добрий', color: 'bg-lime-500', text: 'text-lime-700' },
  { label: 'Надійний', color: 'bg-emerald-500', text: 'text-emerald-600' },
]

export function PasswordStrength({ password }: { password: string }) {
  const score = passwordScore(password)
  const level = LEVELS[score]

  return (
    <div className="flex items-center gap-3">
      <div className="flex flex-1 gap-1">
        {[1, 2, 3, 4].map((i) => (
          <span
            key={i}
            className={`h-1.5 flex-1 rounded-full transition-colors duration-300 ${i <= score ? level.color : 'bg-slate-200'}`}
          />
        ))}
      </div>
      <span className={`w-32 text-right text-xs font-medium ${level.text}`}>{level.label}</span>
    </div>
  )
}
