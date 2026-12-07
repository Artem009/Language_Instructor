import { AuthLayout } from './features/auth/AuthLayout'
import { RegisterForm } from './features/auth/RegisterForm'

// Поки що лише сторінка реєстрації; роутинг додамо разом зі сторінкою входу.
export default function App() {
  return (
    <AuthLayout title="Створіть акаунт" subtitle="Кілька секунд, і можна починати практикувати англійську.">
      <RegisterForm />
    </AuthLayout>
  )
}
