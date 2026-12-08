import { useEffect, useRef, useState } from 'react'

export type Recording = { blob: Blob; durationSeconds: number }

// Формати за спаданням пріоритету: Chrome/Firefox пишуть webm/opus, Safari лише mp4.
const MIME_CANDIDATES = ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus', 'audio/mp4']

function pickMimeType() {
  if (typeof MediaRecorder === 'undefined') return undefined
  return MIME_CANDIDATES.find((t) => MediaRecorder.isTypeSupported(t))
}

export const recordingSupported = () =>
  typeof MediaRecorder !== 'undefined' && !!navigator.mediaDevices?.getUserMedia

// Запис з мікрофона: start() вмикає, stop() вимикає й віддає запис через onDone.
// Після maxSeconds запис зупиняється сам.
export function useRecorder({ maxSeconds, onDone }: { maxSeconds: number; onDone: (r: Recording) => void }) {
  const [recording, setRecording] = useState(false)
  const [elapsed, setElapsed] = useState(0)
  const recorderRef = useRef<MediaRecorder | null>(null)
  const onDoneRef = useRef(onDone)
  useEffect(() => {
    onDoneRef.current = onDone
  })

  async function start() {
    if (recorderRef.current) return
    // Кидає помилку, якщо доступ до мікрофона заборонено.
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    const mimeType = pickMimeType()
    const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined)
    const chunks: Blob[] = []
    const startedAt = performance.now()
    const timer = window.setInterval(() => {
      const seconds = (performance.now() - startedAt) / 1000
      setElapsed(Math.floor(seconds))
      if (seconds >= maxSeconds && recorder.state === 'recording') recorder.stop()
    }, 250)

    recorder.ondataavailable = (e) => {
      if (e.data.size > 0) chunks.push(e.data)
    }
    recorder.onstop = () => {
      window.clearInterval(timer)
      stream.getTracks().forEach((t) => t.stop())
      recorderRef.current = null
      setRecording(false)
      const durationSeconds = Math.min((performance.now() - startedAt) / 1000, maxSeconds)
      const blob = new Blob(chunks, { type: recorder.mimeType || mimeType || 'audio/webm' })
      if (blob.size > 0) onDoneRef.current({ blob, durationSeconds })
    }

    recorderRef.current = recorder
    setElapsed(0)
    setRecording(true)
    recorder.start()
  }

  function stop() {
    const recorder = recorderRef.current
    if (recorder && recorder.state === 'recording') recorder.stop()
  }

  // Вийшли з чату під час запису: зупиняємо мікрофон, нічого не надсилаємо.
  useEffect(
    () => () => {
      const recorder = recorderRef.current
      if (!recorder) return
      onDoneRef.current = () => {}
      recorder.stop()
    },
    [],
  )

  return { recording, elapsed, start, stop }
}
