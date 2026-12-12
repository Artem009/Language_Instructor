// Розбиття тексту повідомлення на слова для режиму читання.

export type Token =
  | { kind: 'word'; text: string; start: number; tappable: boolean }
  | { kind: 'text'; text: string }

// Слово: літери (з діакритикою), всередині можуть бути апостроф або дефіс: don't, well-known.
const WORD = /[\p{L}\p{M}]+(?:['’-][\p{L}\p{M}]+)*/gu
// Натискати можна лише слова латиницею (англійська, німецька, іспанська...), не українські.
const LATIN = /\p{Script=Latin}/u

export function tokenize(text: string): Token[] {
  const tokens: Token[] = []
  let last = 0
  for (const m of text.matchAll(WORD)) {
    const start = m.index
    if (start > last) tokens.push({ kind: 'text', text: text.slice(last, start) })
    tokens.push({ kind: 'word', text: m[0], start, tappable: LATIN.test(m[0]) })
    last = start + m[0].length
  }
  if (last < text.length) tokens.push({ kind: 'text', text: text.slice(last) })
  return tokens
}

// Речення, в якому стоїть символ з позицією `at` (контекст слова для перекладу).
export function sentenceAt(text: string, at: number): string {
  const before = text.slice(0, at)
  const startMatch = before.match(/.*[.!?…\n]\s*/s)
  const start = startMatch ? startMatch[0].length : 0
  const rest = text.slice(at)
  const endMatch = rest.match(/[.!?…]+|\n/)
  const end = endMatch ? at + endMatch.index! + (endMatch[0] === '\n' ? 0 : endMatch[0].length) : text.length
  return text.slice(start, end).trim()
}
