import { ApiError, apiGet, apiPost } from '../../lib/api'
import privacy from '../legal/privacy.md?raw'
import terms from '../legal/terms.md?raw'

// Види згод, як у бекенді (ConsentKind у backend/app/modules/consents/documents.py).
export type ConsentKind = 'adult' | 'terms' | 'privacy' | 'ai_processing'
export type ConsentAccept = { kind: ConsentKind; version: string }
// accepted_at: коли прийнято чинну версію, null = ще не прийнято
export type ConsentsStatus = {
  complete: boolean
  consents: { kind: ConsentKind; version: string; accepted_at: string | null }[]
}

// Версію беремо з самого тексту («Версія 1.0. ...»), тож серверу йде саме та, яку людина бачила.
const documentVersion = (source: string) => source.match(/^Версія (\d+(?:\.\d+)*)/m)?.[1] ?? ''

// adult і ai_processing: версії формулювань галочок у ConsentCheckboxes.tsx.
const VERSIONS: Record<ConsentKind, string> = {
  adult: '1.0',
  terms: documentVersion(terms),
  privacy: documentVersion(privacy),
  ai_processing: '1.0',
}

export const ALL_KINDS = Object.keys(VERSIONS) as ConsentKind[]

export const toAccept = (kinds: ConsentKind[]): ConsentAccept[] => kinds.map((kind) => ({ kind, version: VERSIONS[kind] }))

// Галочки на екрані. Одна може закривати кілька згод: умови й політику приймають разом.
const BOX_KINDS = { adult: ['adult'], documents: ['terms', 'privacy'], ai: ['ai_processing'] } satisfies Record<string, ConsentKind[]>
export type Box = keyof typeof BOX_KINDS
export type CheckedBoxes = Partial<Record<Box, boolean>>

export const boxesFor = (kinds: ConsentKind[]) =>
  (Object.keys(BOX_KINDS) as Box[]).filter((box) => BOX_KINDS[box].some((kind) => kinds.includes(kind)))

export const allChecked = (kinds: ConsentKind[], checked: CheckedBoxes) => boxesFor(kinds).every((box) => checked[box])

export const getConsents = () => apiGet<ConsentsStatus>('/consents')

export const acceptConsents = (kinds: ConsentKind[]) => apiPost<ConsentsStatus>('/consents', { consents: toAccept(kinds) })

// Галочки стоять, але сервер їх не прийняв: сторінку відкрито до оновлення текстів.
export function isConsentsOutdated(err: unknown) {
  return err instanceof ApiError && err.status === 422 && (err.detail as { code?: string } | null)?.code === 'consents_required'
}

export const CONSENTS_OUTDATED = 'Ми щойно оновили умови. Оновіть сторінку, щоб побачити нову версію.'
