import { useEffect } from 'react'
import { ArrowLeftIcon, LogoIcon } from '../../components/icons'
import { Link } from '../../components/Link'
import { Markdown } from './markdown'
import privacy from './privacy.md?raw'
import terms from './terms.md?raw'

export type LegalDoc = 'privacy' | 'terms'

const DOCS: Record<LegalDoc, { source: string; title: string; other: { href: string; label: string } }> = {
  privacy: {
    source: privacy,
    title: 'Політика конфіденційності',
    other: { href: '/terms', label: 'Умови користування' },
  },
  terms: {
    source: terms,
    title: 'Умови користування',
    other: { href: '/privacy', label: 'Політика конфіденційності' },
  },
}

// Політика й умови: відкриті і без входу, і після нього. Тексти лежать поруч у .md.
export function LegalPage({ doc, authed }: { doc: LegalDoc; authed: boolean }) {
  const { source, title, other } = DOCS[doc]

  useEffect(() => {
    const previous = document.title
    document.title = `${title} · Language Instructor`
    window.scrollTo(0, 0)
    return () => {
      document.title = previous
    }
  }, [title])

  return (
    <div className="min-h-full bg-slate-50">
      <header className="sticky top-0 z-10 border-b border-slate-200/80 bg-white/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-3xl items-center justify-between gap-3 px-4 sm:px-6">
          <Link href="/" className="flex min-w-0 items-center gap-2.5">
            <LogoIcon className="size-8 shrink-0" />
            <span className="truncate font-semibold tracking-tight text-slate-900">Language Instructor</span>
          </Link>
          <Link
            href={authed ? '/' : '/login'}
            className="flex shrink-0 items-center gap-1.5 rounded-lg px-2.5 py-2 text-sm font-medium text-slate-600 transition hover:bg-slate-100"
          >
            <ArrowLeftIcon className="size-4" /> {authed ? 'До чатів' : 'До входу'}
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-3xl px-4 py-6 sm:px-6 sm:py-10">
        <article className="rounded-2xl border border-slate-200 bg-white p-5 text-[15px] leading-relaxed text-slate-700 shadow-sm sm:p-10">
          <Markdown source={source} />
        </article>
        <p className="mt-6 text-center text-sm">
          <Link href={other.href} className="font-medium text-indigo-600 hover:text-indigo-700 hover:underline">
            {other.label}
          </Link>
        </p>
      </main>
    </div>
  )
}
