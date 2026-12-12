import { ApiError, apiDelete, apiGet, apiPatch, apiPost, NetworkError } from '../../lib/api'

export type VocabularyWord = {
  id: number
  word: string
  word_lang: string
  translation: string
  translation_lang: string
  context: string | null
  is_active: boolean
  state: 1 | 2 | 3 // 1 вивчається, 2 на повтореннях, 3 забуте, вчиться знову
  due: string
  reps: number
  lapses: number
  created_at: string
}

// Слово зі словника або null, якщо його там немає.
export function lookupWord(word: string, wordLang = 'en') {
  const q = new URLSearchParams({ word, word_lang: wordLang })
  return apiGet<VocabularyWord | null>(`/vocabulary/lookup?${q}`)
}

// Додає слово: AI дає базову форму і переклад. 409 = вже є (слово в detail.word).
export function addWord(word: string, context: string | null, wordLang = 'en', translationLang = 'uk') {
  return apiPost<VocabularyWord>('/vocabulary', {
    word,
    context,
    word_lang: wordLang,
    translation_lang: translationLang,
  })
}

// Слово, яке вже є в словнику, з відповіді 409.
export function existingWord(err: unknown): VocabularyWord | null {
  if (!(err instanceof ApiError) || err.status !== 409) return null
  const detail = err.detail as { word?: VocabularyWord } | null
  return detail?.word ?? null
}

export function vocabularyErrorText(err: unknown): string {
  if (err instanceof NetworkError) return 'Немає зв’язку із сервером'
  if (err instanceof ApiError) {
    if (err.status === 503) return 'Переклад не налаштований на сервері'
    if (err.status === 502) return 'Не вдалося перекласти, спробуйте ще раз'
  }
  return 'Щось пішло не так, спробуйте ще раз'
}

export const WORDS_PAGE = 50

// Сторінка словника, нові слова спершу. active = лише ті, що тренуємо з Ельзою.
export function listWords({ active, offset }: { active: boolean; offset: number }) {
  const q = new URLSearchParams({ limit: String(WORDS_PAGE), offset: String(offset) })
  if (active) q.set('is_active', 'true')
  return apiGet<VocabularyWord[]>(`/vocabulary?${q}`)
}

export function updateWord(id: number, patch: { is_active?: boolean; translation?: string }) {
  return apiPatch<VocabularyWord>(`/vocabulary/${id}`, patch)
}

export function deleteWord(id: number) {
  return apiDelete(`/vocabulary/${id}`)
}

export const CARDS_PAGE = 20
// Скільки максимум рахуємо для лічильника «Картки (N)»; більше показуємо як «99+».
export const CARDS_COUNT_MAX = 100

// Слова, яким настав час повторення, спершу найстаріші.
export function getCards(limit = CARDS_PAGE, wordLang = 'en') {
  const q = new URLSearchParams({ limit: String(limit), word_lang: wordLang })
  return apiGet<VocabularyWord[]>(`/vocabulary/cards?${q}`)
}

// 1 «Не знаю», 2 «Важко», 3 «Знаю», 4 «Легко». Повертає слово з новою датою повтору.
export type Rating = 1 | 2 | 3 | 4

export function reviewWord(id: number, rating: Rating) {
  return apiPost<VocabularyWord>(`/vocabulary/${id}/review`, { rating })
}
