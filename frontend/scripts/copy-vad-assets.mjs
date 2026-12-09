// Копіює файли VAD (модель Silero, AudioWorklet, wasm onnxruntime) у public/vad/,
// щоб усе віддавав наш сервер, без CDN. Запускається перед `npm run dev` і `npm run build`.
import { copyFileSync, mkdirSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = join(dirname(fileURLToPath(import.meta.url)), '..')
const out = join(root, 'public', 'vad')
const vad = join(root, 'node_modules', '@ricky0123', 'vad-web', 'dist')
const ort = join(root, 'node_modules', 'onnxruntime-web', 'dist')

const files = [
  [vad, 'vad.worklet.bundle.min.js'],
  [vad, 'silero_vad_v5.onnx'],
  [ort, 'ort-wasm-simd-threaded.wasm'],
  [ort, 'ort-wasm-simd-threaded.mjs'],
]

mkdirSync(out, { recursive: true })
for (const [dir, name] of files) copyFileSync(join(dir, name), join(out, name))
console.log(`VAD assets -> public/vad/ (${files.length} files)`)
