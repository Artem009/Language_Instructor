import { MicVAD, utils } from '@ricky0123/vad-web'
import { useEffect, useRef, useState } from 'react'
import type { VoiceConfig } from './api'
import type { Recording } from './useRecorder'

// idle: VAD вимкнено; loading: вантажимо модель і просимо мікрофон;
// listening: чекаємо на мовлення; speaking: людина говорить; paused: мікрофон на паузі.
export type VadStatus = 'idle' | 'loading' | 'listening' | 'speaking' | 'paused'

// Файли VAD (модель, worklet, wasm) лежать у public/vad/, див. scripts/copy-vad-assets.mjs.
const ASSET_PATH = `${import.meta.env.BASE_URL}vad/`
const SAMPLE_RATE = 16000 // VAD віддає аудіо 16 кГц, моно

export const vadSupported = () =>
  typeof AudioWorkletNode !== 'undefined' && !!navigator.mediaDevices?.getUserMedia

// Перетворює фразу з VAD (Float32Array, 16 кГц) у WAV 16-біт, який приймає POST /rooms/{id}/voice.
function toRecording(audio: Float32Array): Recording {
  const wav = utils.encodeWAV(audio, 1, SAMPLE_RATE, 1, 16)
  return { blob: new Blob([wav], { type: 'audio/wav' }), durationSeconds: audio.length / SAMPLE_RATE }
}

// Розпізнавання мовлення в браузері (Silero VAD): сам визначає початок і кінець фрази
// й віддає готовий запис через onPhrase. Тривалість тиші, мінімальна довжина мовлення
// й чутливість беруться з config (GET /voice/config, тобто з кореневого .env).
// start() вмикає мікрофон, pause()/resume() ставлять на паузу (напр. поки грає відповідь),
// stop() вимикає мікрофон зовсім.
export function useVad({ config, onPhrase }: { config: VoiceConfig | null; onPhrase: (r: Recording) => void }) {
  const [status, setStatus] = useState<VadStatus>('idle')
  const vadRef = useRef<MicVAD | null>(null)
  const startingRef = useRef(false)
  const onPhraseRef = useRef(onPhrase)
  useEffect(() => {
    onPhraseRef.current = onPhrase
  })

  async function start() {
    if (!config || vadRef.current || startingRef.current) return
    startingRef.current = true
    setStatus('loading')
    try {
      // Кидає помилку, якщо доступ до мікрофона заборонено або модель не завантажилась.
      const vad = await MicVAD.new({
        model: 'v5',
        baseAssetPath: ASSET_PATH,
        onnxWASMBasePath: ASSET_PATH,
        positiveSpeechThreshold: config.vad_threshold,
        // Рекомендація авторів Silero: поріг кінця мовлення на 0.15 нижчий за поріг початку.
        negativeSpeechThreshold: Math.max(config.vad_threshold - 0.15, 0.01),
        redemptionMs: config.silence_ms,
        minSpeechMs: config.min_speech_ms,
        preSpeechPadMs: 300,
        startOnLoad: false,
        onSpeechStart: () => setStatus('speaking'),
        onVADMisfire: () => setStatus('listening'),
        onSpeechEnd: (audio) => {
          setStatus('listening')
          onPhraseRef.current(toRecording(audio))
        },
      })
      vadRef.current = vad
      await vad.start()
      setStatus('listening')
    } catch (err) {
      setStatus('idle')
      throw err
    } finally {
      startingRef.current = false
    }
  }

  // Пауза: мікрофон не слухає, незавершена фраза відкидається.
  async function pause() {
    const vad = vadRef.current
    if (!vad) return
    await vad.pause()
    setStatus('paused')
  }

  async function resume() {
    const vad = vadRef.current
    if (!vad) return
    await vad.start()
    setStatus('listening')
  }

  async function stop() {
    const vad = vadRef.current
    vadRef.current = null
    setStatus('idle')
    if (vad) await vad.destroy()
  }

  // Нові значення з .env застосовуються без перезапуску мікрофона.
  useEffect(() => {
    if (!config) return
    vadRef.current?.setOptions({
      positiveSpeechThreshold: config.vad_threshold,
      negativeSpeechThreshold: Math.max(config.vad_threshold - 0.15, 0.01),
      redemptionMs: config.silence_ms,
      minSpeechMs: config.min_speech_ms,
    })
  }, [config])

  // Вийшли з чату: вимикаємо мікрофон, нічого не надсилаємо.
  useEffect(
    () => () => {
      const vad = vadRef.current
      vadRef.current = null
      onPhraseRef.current = () => {}
      void vad?.destroy()
    },
    [],
  )

  return { status, start, pause, resume, stop }
}
