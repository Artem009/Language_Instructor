import { useEffect, useState } from 'react'

// Режим читання: великий шрифт, кожне слово можна натиснути. Вмикається для всіх чатів
// і пам'ятається між сесіями.
const KEY = 'li:reading-mode'

export function useReadingMode(): [boolean, (on: boolean) => void] {
  const [on, setOn] = useState(() => localStorage.getItem(KEY) === '1')

  // Синхронізація між вкладками.
  useEffect(() => {
    const onStorage = (e: StorageEvent) => {
      if (e.key === KEY) setOn(e.newValue === '1')
    }
    window.addEventListener('storage', onStorage)
    return () => window.removeEventListener('storage', onStorage)
  }, [])

  function set(value: boolean) {
    setOn(value)
    if (value) localStorage.setItem(KEY, '1')
    else localStorage.removeItem(KEY)
  }

  return [on, set]
}
