import { useCallback, useEffect, useRef, useState } from 'react'
import { previewErrorText, previewVoice } from './api'

type State = { code: string | null; status: 'idle' | 'loading' | 'playing'; error: string | null }

// Прослуховування голосу: одночасно грає лише один зразок. Зразки тримаємо в пам'яті
// сторінки (і сервер кешує), тож повторний клік грає одразу.
export function useVoicePreview() {
  const [state, setState] = useState<State>({ code: null, status: 'idle', error: null })
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const urls = useRef(new Map<string, string>())
  const requestId = useRef(0)

  const stop = useCallback(() => {
    requestId.current += 1
    audioRef.current?.pause()
    audioRef.current = null
    setState((s) => ({ ...s, code: null, status: 'idle' }))
  }, [])

  const play = useCallback(
    async (code: string, intonation: string | null) => {
      audioRef.current?.pause()
      const id = ++requestId.current
      const key = `${code}|${intonation ?? ''}`
      setState({ code, status: 'loading', error: null })
      try {
        let url = urls.current.get(key)
        if (!url) {
          url = URL.createObjectURL(await previewVoice(code, intonation))
          urls.current.set(key, url)
        }
        if (id !== requestId.current) return
        const audio = new Audio(url)
        audioRef.current = audio
        audio.onended = () => {
          if (audioRef.current === audio) setState({ code: null, status: 'idle', error: null })
        }
        await audio.play()
        if (id === requestId.current) setState({ code, status: 'playing', error: null })
      } catch (err) {
        if (id !== requestId.current) return
        setState({ code: null, status: 'idle', error: previewErrorText(err) })
      }
    },
    [],
  )

  useEffect(() => {
    const map = urls.current
    return () => {
      audioRef.current?.pause()
      map.forEach((url) => URL.revokeObjectURL(url))
    }
  }, [])

  return { ...state, play, stop }
}
