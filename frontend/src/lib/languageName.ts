// Назва мови українською у відмінку для текстів інтерфейсу: de -> «німецькою» / «німецьку».
// Назви бере браузер (Intl.DisplayNames), тож нова мова в таблиці languages не потребує змін тут.
const names = new Intl.DisplayNames(['uk'], { type: 'language' })

// Основа без закінчення: «німецька» -> «німецьк». null, якщо назва не відмінюється так
// (напр. «гінді») або браузер не знає мови чи українських назв.
function stem(code: string): string | null {
  try {
    const name = names.of(code)
    return name && /^[а-щьюяєіїґ’']+а$/.test(name) ? name.slice(0, -1) : null
  } catch {
    return null
  }
}

// Говоріть (чим?) німецькою
export function languageBy(code: string): string {
  const s = stem(code)
  return s ? `${s}ою` : 'мовою, яку вивчаєте'
}

// Практикуйте (що?) німецьку
export function languageObject(code: string): string {
  const s = stem(code)
  return s ? `${s}у` : 'мову, яку вивчаєте'
}
