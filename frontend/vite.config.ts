import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import fs from 'fs'
import path from 'path'
import { fileURLToPath } from 'url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))

function backendTarget() {
  try {
    const raw = fs.readFileSync(path.join(__dirname, '..', 'config', 'runtime_port.json'), 'utf8')
    const j = JSON.parse(raw) as { backend_port?: number; backend?: number }
    const p = j.backend_port ?? j.backend ?? 5000
    return `http://127.0.0.1:${p}`
  } catch {
    return 'http://127.0.0.1:5000'
  }
}

const target = backendTarget()

/** 离线视频分析可能超过数分钟，避免代理与浏览器同时 120s 断开 */
const apiProxy = {
  target,
  changeOrigin: true,
  timeout: 30 * 60 * 1000,
} as const

export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      '/api': { ...apiProxy },
    },
  },
  preview: {
    proxy: {
      '/api': { ...apiProxy },
    },
  },
})
