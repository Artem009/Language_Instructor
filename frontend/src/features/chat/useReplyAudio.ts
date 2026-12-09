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
  // Хто чекає, поки дограє поточна відповідь (цикл режиму розмови).
  const doneRef = useRef<(() => void) | null>(null)
  const urlsRef = useRef(urls)
  useEffect(() => {
    urlsRef.current = urls
  })

  function player() {
    if (!audioRef.current) {
      const audio = new Audio()
      audio.onended = audio.onpause = audio.onerror = () => {
        setPlayingId(null)
        finish()
      }
      audioRef.current = audio
    }
    return audioRef.current
  }

  function finish() {
    const done = doneRef.current
    doneRef.current = null
    done?.()
  }

  // Повертає проміс, що виконується, коли звук дограв, його зупинили або він не заграв.
  function play(messageId: number, url = urlsRef.current[messageId]): Promise<void> {
    if (!url) return Promise.resolve()
    finish()
    const audio = player()
    audio.src = url
    setPlayingId(messageId)
    const done = new Promise<void>((resolve) => {
      doneRef.current = resolve
    })
    // Браузер може заборонити автопрогравання: тоді лишається кнопка повтору.
    audio.play().catch(() => {
      setPlayingId(null)
      finish()
    })
    return done
  }

  function stop() {
    audioRef.current?.pause()
  }

  // Додає аудіо відповіді й одразу програє його (autoplay). Проміс виконується, коли дограло.
  function add(messageId: number, base64: string, mime: string, { autoplay = true } = {}): Promise<void> {
    const url = URL.createObjectURL(base64ToBlob(base64, mime))
    setUrls((u) => ({ ...u, [messageId]: url }))
    return autoplay ? play(messageId, url) : Promise.resolve()
  }

  function toggle(messageId: number) {
    if (playingId === messageId) stop()
    else play(messageId)
  }

  // Вийшли з чату: зупиняємо звук і звільняємо пам'ять.
  useEffect(
    () => () => {
      audioRef.current?.pause()
      finish()
      Object.values(urlsRef.current).forEach((url) => URL.revokeObjectURL(url))
    },
    [],
  )

  return { has: (id: number) => id in urls, playingId, add, toggle, stop }
}
