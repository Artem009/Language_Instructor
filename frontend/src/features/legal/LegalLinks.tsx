// Посилання на політику й умови. Відкриваються в новій вкладці, щоб не втратити заповнену форму.
export function LegalLinks({ className = '' }: { className?: string }) {
  const link = 'underline-offset-2 transition hover:text-slate-700 hover:underline'
  return (
    <p className={`flex flex-wrap items-center gap-x-4 gap-y-1 text-slate-500 ${className}`}>
      <a href="/privacy" target="_blank" rel="noreferrer" className={link}>
        Політика конфіденційності
      </a>
      <a href="/terms" target="_blank" rel="noreferrer" className={link}>
        Умови користування
      </a>
    </p>
  )
}
