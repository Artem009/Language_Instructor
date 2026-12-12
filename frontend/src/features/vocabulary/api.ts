import { ApiError, apiGet, apiPost, NetworkError } from '../../lib/api'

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
