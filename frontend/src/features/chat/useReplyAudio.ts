import { useEffect, useRef, useState } from 'react'

function base64ToBlob(base64: string, mime: string) {
  const bin = atob(base64)
  const bytes = new Uint8Array(bin.length)
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i)
  return new Blob([bytes], { type: mime })
}

// Озвучені відповіді AI: зберігаємо лише в пам'яті вкладки (object URL на повідомлення),
// грає один плеєр на весь чат. Після перезавантаження сторінки аудіо немає.
export function useReplyAudio() {
  const [urls, setUrls] = useState<Record<number, string>>({})
  const [playingId, setPlayingId] = useState<number | null>(null)
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const urlsRef = useRef(urls)
  useEffect(() => {
    urlsRef.current = urls
  })

  function player() {
    if (!audioRef.current) {
      const audio = new Audio()
      audio.onended = audio.onpause = () => setPlayingId(null)
      audioRef.current = audio
    }
    return audioRef.current
  }

  function play(messageId: number, url = urlsRef.current[messageId]) {
    if (!url) return
    const audio = player()
    audio.src = url
    setPlayingId(messageId)
    // Браузер може заборонити автопрогравання: тоді лишається кнопка повтору.
    audio.play().catch(() => setPlayingId(null))
  }

  function stop() {
    audioRef.current?.pause()
  }

  // Додає аудіо відповіді й одразу програє його (autoplay).
  function add(messageId: number, base64: string, mime: string, { autoplay = true } = {}) {
    const url = URL.createObjectURL(base64ToBlob(base64, mime))
    setUrls((u) => ({ ...u, [messageId]: url }))
    if (autoplay) play(messageId, url)
  }

  function toggle(messageId: number) {
    if (playingId === messageId) stop()
    else play(messageId)
  }

  // Вийшли з чату: зупиняємо звук і звільняємо пам'ять.
  useEffect(
    () => () => {
      audioRef.current?.pause()
      Object.values(urlsRef.current).forEach((url) => URL.revokeObjectURL(url))
    },
    [],
  )

  return { has: (id: number) => id in urls, playingId, add, toggle, stop }
}
