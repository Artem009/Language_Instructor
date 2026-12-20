import type { Gender } from './api'

const AVATAR_COLORS: Record<Gender, string> = {
  female: 'from-fuchsia-500 to-rose-400',
  male: 'from-sky-500 to-indigo-500',
}

// Кружечок з першою літерою імені персонажа; колір за статтю.
export function CompanionAvatar({ name, gender, size = 'size-12 text-lg' }: { name: string; gender: Gender; size?: string }) {
  return (
    <div
      className={`flex shrink-0 items-center justify-center rounded-full bg-gradient-to-br font-semibold text-white ${AVATAR_COLORS[gender]} ${size}`}
    >
      {name.trim().charAt(0).toUpperCase() || '?'}
    </div>
  )
}
