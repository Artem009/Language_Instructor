import { useEffect } from 'react'
import { AuthLayout } from './features/auth/AuthLayout'
import { LoginForm } from './features/auth/LoginForm'
import { RegisterForm } from './features/auth/RegisterForm'
import { Dashboard, type DashboardView } from './features/chat/Dashboard'
import { LegalPage, type LegalDoc } from './features/legal/LegalPage'
import { useToken } from './lib/auth'
import { navigate, usePath } from './lib/router'

// Маршрути: /privacy і /terms (для всіх), /login, /register (лише без токена), /, /chats/:id, /vocabulary, /cards, /profile, /plans, /stats і /companions (лише з токеном).
type Route = { redirect: string } | { page: 'legal'; doc: LegalDoc } | { page: 'login' } | { page: 'register' } | { page: 'dashboard'; view: DashboardView }

function resolve(path: string, authed: boolean): Route {
  if (path === '/privacy') return { page: 'legal', doc: 'privacy' }
  if (path === '/terms') return { page: 'legal', doc: 'terms' }
  if (path === '/login') return authed ? { redirect: '/' } : { page: 'login' }
  if (path === '/register') return authed ? { redirect: '/' } : { page: 'register' }
  if (!authed) return { redirect: '/login' }
  const chat = path.match(/^\/chats\/(\d+)$/)
  if (chat) return { page: 'dashboard', view: { kind: 'chat', roomId: Number(chat[1]) } }
  if (path === '/vocabulary') return { page: 'dashboard', view: { kind: 'vocabulary' } }
  if (path === '/cards') return { page: 'dashboard', view: { kind: 'cards' } }
  if (path === '/profile') return { page: 'dashboard', view: { kind: 'profile' } }
  if (path === '/plans') return { page: 'dashboard', view: { kind: 'plans' } }
  if (path === '/stats') return { page: 'dashboard', view: { kind: 'stats' } }
  if (path === '/companions') return { page: 'dashboard', view: { kind: 'companions' } }
  if (path === '/') return { page: 'dashboard', view: { kind: 'home' } }
  return { redirect: '/' }
}

export default function App() {
  const path = usePath()
  const token = useToken()
  const route = resolve(path, !!token)
  const redirect = 'redirect' in route ? route.redirect : null

  useEffect(() => {
    if (redirect) navigate(redirect, { replace: true })
  }, [redirect])

  if ('redirect' in route) return null

  if (route.page === 'legal') return <LegalPage doc={route.doc} authed={!!token} />
  if (route.page === 'login') {
    return (
      <AuthLayout title="З поверненням!" subtitle="Увійдіть, щоб продовжити розмови.">
        <LoginForm />
      </AuthLayout>
    )
  }
  if (route.page === 'register') {
    return (
      <AuthLayout title="Створіть акаунт" subtitle="Кілька секунд, і можна починати розмовляти.">
        <RegisterForm />
      </AuthLayout>
    )
  }
  return <Dashboard view={route.view} />
}
