import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig, type Plugin } from 'vite'

// onnxruntime-web (VAD) динамічно імпортує public/vad/ort-wasm-simd-threaded.mjs. Dev-сервер Vite
// додає до такого імпорту `?import` і відмовляється віддавати файл з public (500).
// Прибираємо query для /vad/, щоб файл віддавався як є. У збірці (npm run build) цього немає.
const serveVadAssetsAsIs: Plugin = {
  name: 'serve-vad-assets-as-is',
  apply: 'serve',
  configureServer(server) {
    server.middlewares.use((req, _res, next) => {
      if (req.url?.startsWith('/vad/')) req.url = req.url.split('?')[0]
      next()
    })
  },
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss(), serveVadAssetsAsIs],
  server: { port: 5173 },
})
