import { useId, type SVGProps } from 'react'

type IconProps = SVGProps<SVGSVGElement>

const base = {
  fill: 'none',
  stroke: 'currentColor',
  strokeWidth: 1.8,
  strokeLinecap: 'round' as const,
  strokeLinejoin: 'round' as const,
  viewBox: '0 0 24 24',
  'aria-hidden': true,
}

// Звукова хвиля: режим розмови (вільні руки).
export const WaveIcon = (p: IconProps) => (
  <svg {...base} {...p}><path d="M4 10v4M8 7v10M12 4v16M16 7v10M20 10v4" /></svg>
)
// Стовпчики: статистика.
export const ChartIcon = (p: IconProps) => (
  <svg {...base} {...p}><path d="M4 20h16" /><path d="M7 16v-5M12 16V6M17 16v-8" /></svg>
)
// Корона: тарифи.
export const CrownIcon = (p: IconProps) => (
  <svg {...base} {...p}><path d="M3.5 8.5 7.5 12 12 5l4.5 7 4-3.5-1.8 9.5H5.3Z" /><path d="M5.5 21h13" /></svg>
)
export const UserIcon = (p: IconProps) => (
  <svg {...base} {...p}><circle cx="12" cy="8" r="4" /><path d="M4 20c1.5-3.5 4.5-5 8-5s6.5 1.5 8 5" /></svg>
)
export const MailIcon = (p: IconProps) => (
  <svg {...base} {...p}><rect x="3" y="5" width="18" height="14" rx="3" /><path d="m4 7 8 6 8-6" /></svg>
)
export const LockIcon = (p: IconProps) => (
  <svg {...base} {...p}><rect x="4.5" y="10.5" width="15" height="10" rx="2.5" /><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3" /></svg>
)
export const EyeIcon = (p: IconProps) => (
  <svg {...base} {...p}><path d="M2.5 12S6 5 12 5s9.5 7 9.5 7-3.5 7-9.5 7-9.5-7-9.5-7Z" /><circle cx="12" cy="12" r="3" /></svg>
)
export const EyeOffIcon = (p: IconProps) => (
  <svg {...base} {...p}><path d="M10.6 5.1A9.6 9.6 0 0 1 12 5c6 0 9.5 7 9.5 7a16 16 0 0 1-2.6 3.4M6.6 6.6C3.9 8.3 2.5 12 2.5 12s3.5 7 9.5 7a9 9 0 0 0 5.4-1.6" /><path d="m3 3 18 18M9.9 9.9a3 3 0 0 0 4.2 4.2" /></svg>
)
export const AlertIcon = (p: IconProps) => (
  <svg {...base} {...p}><circle cx="12" cy="12" r="9" /><path d="M12 7.5v5.5M12 16.5h.01" /></svg>
)
export const CheckIcon = (p: IconProps) => (
  <svg {...base} {...p}><path d="m5 12.5 4.5 4.5L19 7.5" /></svg>
)
export const SpinnerIcon = (p: IconProps) => (
  <svg viewBox="0 0 24 24" fill="none" aria-hidden {...p}>
    <circle cx="12" cy="12" r="9" stroke="currentColor" strokeOpacity=".25" strokeWidth="3" />
    <path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
  </svg>
)
export function LogoIcon(p: IconProps) {
  // Унікальний id градієнта: інакше прихований екземпляр ламає видимий.
  const gid = useId()
  return (
  <svg viewBox="0 0 32 32" aria-hidden {...p}>
    <defs>
      <linearGradient id={gid} x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stopColor="#6366f1" />
        <stop offset="1" stopColor="#d946ef" />
      </linearGradient>
    </defs>
    <rect width="32" height="32" rx="9" fill={`url(#${gid})`} />
    <path d="M9 11.5A3.5 3.5 0 0 1 12.5 8h7A3.5 3.5 0 0 1 23 11.5v4a3.5 3.5 0 0 1-3.5 3.5H15l-4 3.5V19a2.5 2.5 0 0 1-2-2.5z" fill="#fff" />
  </svg>
  )
}
export const PlusIcon = (p: IconProps) => (
  <svg {...base} {...p}><path d="M12 5v14M5 12h14" /></svg>
)
export const CloseIcon = (p: IconProps) => (
  <svg {...base} {...p}><path d="M6 6l12 12M18 6 6 18" /></svg>
)
export const SendIcon = (p: IconProps) => (
  <svg {...base} {...p}><path d="M5 12 3.5 4.5 20.5 12 3.5 19.5 5 12Zm0 0h7" /></svg>
)
export const LogoutIcon = (p: IconProps) => (
  <svg {...base} {...p}><path d="M14 4h3.5A2.5 2.5 0 0 1 20 6.5v11a2.5 2.5 0 0 1-2.5 2.5H14" /><path d="M10 16.5 5.5 12 10 7.5M5.5 12H15" /></svg>
)
export const ChatIcon = (p: IconProps) => (
  <svg {...base} {...p}><path d="M5 6.5A2.5 2.5 0 0 1 7.5 4h9A2.5 2.5 0 0 1 19 6.5v7a2.5 2.5 0 0 1-2.5 2.5H11l-4 3.5V16h0a2 2 0 0 1-2-2Z" /></svg>
)
export const ArrowLeftIcon = (p: IconProps) => (
  <svg {...base} {...p}><path d="M15 5.5 8.5 12l6.5 6.5" /></svg>
)
export const SparklesIcon = (p: IconProps) => (
  <svg {...base} {...p}><path d="M12 3.5 13.8 9l5.7 1.8-5.7 1.9L12 18.5l-1.8-5.8-5.7-1.9L10.2 9 12 3.5ZM19 16l.7 2 2 .8-2 .7L19 21.5l-.7-2-2-.7 2-.8.7-2Z" /></svg>
)
export const MicIcon = (p: IconProps) => (
  <svg {...base} {...p}><rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M8.5 21h7" /></svg>
)
export const StopIcon = (p: IconProps) => (
  <svg {...base} {...p}><rect x="6.5" y="6.5" width="11" height="11" rx="2" fill="currentColor" /></svg>
)
export const SpeakerIcon = (p: IconProps) => (
  <svg {...base} {...p}><path d="M4 9.5h3l4.5-4v13l-4.5-4H4a1 1 0 0 1-1-1v-3a1 1 0 0 1 1-1Z" /><path d="M15.5 9a4 4 0 0 1 0 6M18 6.5a7.5 7.5 0 0 1 0 11" /></svg>
)
// Книга: словник.
export const BookIcon = (p: IconProps) => (
  <svg {...base} {...p}><path d="M5 5.5A2.5 2.5 0 0 1 7.5 3H19v15H7.5A2.5 2.5 0 0 0 5 20.5v-15Z" /><path d="M5 20.5A2.5 2.5 0 0 1 7.5 18H19v3H7.5" /><path d="M9 7.5h6" /></svg>
)
export const TrashIcon = (p: IconProps) => (
  <svg {...base} {...p}><path d="M4.5 7h15M9.5 7V4.5h5V7M6.5 7l.8 12a1.5 1.5 0 0 0 1.5 1.5h6.4a1.5 1.5 0 0 0 1.5-1.5l.8-12M10 11v5.5M14 11v5.5" /></svg>
)
// Стопка карток: повторення слів.
export const CardsIcon = (p: IconProps) => (
  <svg {...base} {...p}><rect x="3.5" y="7" width="13" height="13" rx="2.5" /><path d="M7.5 4h10A2.5 2.5 0 0 1 20 6.5v10" /></svg>
)
// Налаштування (шестерня): профіль, мови й рівень.
export const SettingsIcon = (p: IconProps) => (
  <svg {...base} {...p}>
    <circle cx="12" cy="12" r="3" />
    <path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1Z" />
  </svg>
)
export const ChevronDownIcon = (p: IconProps) => (
  <svg {...base} {...p}><path d="m6 9 6 6 6-6" /></svg>
)
// Двоє людей: персонажі.
export const UsersIcon = (p: IconProps) => (
  <svg {...base} {...p}><circle cx="9" cy="8.5" r="3.5" /><path d="M2.5 19.5c1.2-3 3.6-4.5 6.5-4.5s5.3 1.5 6.5 4.5" /><path d="M15.5 5.2a3.5 3.5 0 0 1 0 6.6M18 15.3c1.5.7 2.7 2.1 3.5 4.2" /></svg>
)
export const PencilIcon = (p: IconProps) => (
  <svg {...base} {...p}><path d="M14.5 5.5 18.5 9.5M4 20l1-4.5L15.8 4.7a1.8 1.8 0 0 1 2.5 0l1 1a1.8 1.8 0 0 1 0 2.5L8.5 19Z" /></svg>
)
export const PlayIcon = (p: IconProps) => (
  <svg {...base} {...p}><path d="M8 5.5v13l10.5-6.5Z" fill="currentColor" /></svg>
)
