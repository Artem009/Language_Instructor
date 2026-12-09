import { useEffect, useState } from 'react'

// Стан блокування екрана: ще не просили, тримаємо, або браузер не дав
// (немає Wake Lock API, сторінка не по HTTPS / не localhost, режим економії батареї).
export type WakeLockState = 'off' | 'on' | 'unavailable'

// Поки active = true, екран не гасне (Screen Wake Lock API). Браузер сам знімає блокування,
// коли вкладка ховається, тому при поверненні на вкладку просимо його знову.
export function useWakeLock(active: boolean): WakeLockState {
  const supported = 'wakeLock' in navigator
  // Результат останнього запиту (оновлюється асинхронно).
  const [state, setState] = useState<WakeLockState>('off')

  useEffect(() => {
    if (!active || !supported) return
    let sentinel: WakeLockSentinel | null = null
    let cancelled = false

    async function request() {
      if (document.visibilityState !== 'visible' || (sentinel && !sentinel.released)) return
      try {
        const lock = await navigator.wakeLock.request('screen')
        if (cancelled) {
          void lock.release()
          return
        }
        sentinel = lock
        setState('on')
      } catch {
        if (!cancelled) setState('unavailable')
      }
    }

    void request()
    document.addEventListener('visibilitychange', request)
    return () => {
      cancelled = true
      document.removeEventListener('visibilitychange', request)
      void sentinel?.release()
    }
  }, [active, supported])

  if (!active) return 'off'
  return supported ? state : 'unavailable'
}
