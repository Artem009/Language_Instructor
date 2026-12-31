import { Fragment, type ReactNode } from 'react'

// Маленький рендер Markdown для юридичних текстів (privacy.md, terms.md): заголовки #/##, абзаци,
// списки «- », таблиці, **жирний**, [посилання](url) і email. Іншого в цих файлах не буває,
// тож окрема бібліотека не потрібна.

const INLINE = /\*\*(.+?)\*\*|\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)|([\w.+-]+@[\w-]+(?:\.[\w-]+)+)/g
const LINK = 'font-medium text-indigo-600 hover:text-indigo-700 hover:underline'

function inline(text: string): ReactNode[] {
  const out: ReactNode[] = []
  let last = 0
  for (const m of text.matchAll(INLINE)) {
    if (m.index > last) out.push(text.slice(last, m.index))
    const [whole, bold, label, url, email] = m
    if (bold) {
      out.push(
        <strong key={m.index} className="font-semibold text-slate-900">
          {bold}
        </strong>,
      )
    } else if (url) {
      out.push(
        <a key={m.index} href={url} target="_blank" rel="noreferrer" className={LINK}>
          {label}
        </a>,
      )
    } else {
      out.push(
        <a key={m.index} href={`mailto:${email}`} className={`${LINK} break-words`}>
          {email}
        </a>,
      )
    }
    last = m.index + whole.length
  }
  if (last < text.length) out.push(text.slice(last))
  return out
}

const cells = (row: string) =>
  row
    .replace(/^\||\|$/g, '')
    .split('|')
    .map((c) => c.trim())

function Table({ lines }: { lines: string[] }) {
  const head = cells(lines[0])
  // lines[1] це роздільник | --- | --- |
  const rows = lines.slice(2).map(cells)
  return (
    <>
      <div className="mt-4 hidden overflow-hidden rounded-xl border border-slate-200 sm:block">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-slate-500">
            <tr>
              {head.map((h) => (
                <th key={h} scope="col" className="px-4 py-2.5 font-medium">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {rows.map((row) => (
              <tr key={row[0]} className="align-top">
                {row.map((c, i) => (
                  <td key={head[i]} className={`px-4 py-3 ${i === 0 ? 'font-medium text-slate-900' : ''}`}>
                    {inline(c)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {/* На телефоні таблиця з кількома колонками не вміщується: кожен рядок стає карткою. */}
      <ul className="mt-4 space-y-2.5 sm:hidden">
        {rows.map((row) => (
          <li key={row[0]} className="rounded-xl border border-slate-200 p-3.5 text-sm">
            <p className="font-medium text-slate-900">{inline(row[0])}</p>
            {row.slice(1).map((c, i) => (
              <p key={head[i + 1]} className="mt-1.5">
                {row.length > 2 && <span className="block text-xs text-slate-500">{head[i + 1]}</span>}
                {inline(c)}
              </p>
            ))}
          </li>
        ))}
      </ul>
    </>
  )
}

export function Markdown({ source }: { source: string }) {
  return source
    .trim()
    .split(/\n{2,}/)
    .map((block, i) => <Fragment key={i}>{renderBlock(block)}</Fragment>)
}

function renderBlock(block: string): ReactNode {
  const lines = block.split('\n')
  if (block.startsWith('## ')) {
    return <h2 className="mt-9 text-lg font-semibold tracking-tight text-slate-900">{block.slice(3)}</h2>
  }
  if (block.startsWith('# ')) {
    return <h1 className="text-[28px] leading-tight font-semibold tracking-tight text-slate-900">{block.slice(2)}</h1>
  }
  if (block.startsWith('- ')) {
    return (
      <ul className="mt-3 list-disc space-y-1.5 pl-5 marker:text-slate-300">
        {lines.map((l) => (
          <li key={l}>{inline(l.slice(2))}</li>
        ))}
      </ul>
    )
  }
  if (block.startsWith('|')) return <Table lines={lines} />
  return <p className="mt-3">{inline(block)}</p>
}
