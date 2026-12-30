import { useSyncExternalStore } from 'react'

// JWT зберігаємо в localStorage і шлемо в заголовку Authorization: Bearer.
const TOKEN_KEY = 'li:token'
// Ім'я для вітального тосту: ставимо після реєстрації, показуємо один раз.
const WELCOME_KEY = 'li:welcome'
// Акаунт щойно видалено: сторінка входу один раз показує підтвердження.
const DELETED_KEY = 'li:account-deleted'

const listeners = new Set<() => void>()
const emit = () => listeners.forEach((l) => l())

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token: string) {
  localStorage.setItem(TOKEN_KEY, token)
  emit()
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY)
  emit()
}

function subscribe(listener: () => void) {
  listeners.add(listener)
  // Вихід в іншій вкладці теж розлогінює цю.
  const onStorage = (e: StorageEvent) => e.key === TOKEN_KEY && listener()
  window.addEventListener('storage', onStorage)
  return () => {
    listeners.delete(listener)
    window.removeEventListener('storage', onStorage)
  }
}

// Поточний токен як React-стан: компоненти перемальовуються при вході й виході.
export function useToken() {
  return useSyncExternalStore(subscribe, getToken)
}

export function setWelcome(name: string) {
  sessionStorage.setItem(WELCOME_KEY, name)
}

export function peekWelcome(): string | null {
  return sessionStorage.getItem(WELCOME_KEY)
}

export function consumeWelcome() {
  sessionStorage.removeItem(WELCOME_KEY)
}

export function setAccountDeleted() {
  sessionStorage.setItem(DELETED_KEY, '1')
}

export function peekAccountDeleted(): boolean {
  return sessionStorage.getItem(DELETED_KEY) !== null
}

export function consumeAccountDeleted() {
  sessionStorage.removeItem(DELETED_KEY)
}
