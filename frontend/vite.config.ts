import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import react from '@vitejs/plugin-react'
import tailwind from '@tailwindcss/vite'
import { defineConfig } from 'vite'

// Only these two summary values per population enter the bundle. Match M06's LF pin.
function historicalTimings() {
  try {
    const report = readFileSync(new URL('../benchmarks/evaluation_report.json', import.meta.url), 'utf8').replaceAll('\r\n', '\n')
    if (createHash('sha256').update(report).digest('hex') !==
      '3eb8fbbe332f33a8397c85114b03f8b6c031df367b87d93dd25f83e624abff5b') return null
    const model = JSON.parse(report).models.selected
    return Object.fromEntries(['held_out', 'synthetic'].map(name => {
      const { p50_ms, p95_ms } = model[name].performance.single
      return [name, { p50_ms, p95_ms }]
    }))
  } catch { return null }
}

const local = { host: '127.0.0.1', port: 5173, strictPort: true }
export default defineConfig({
  plugins: [react(), tailwind()],
  server: local,
  preview: local,
  build: {
    rolldownOptions: {
      output: {
        codeSplitting: {
          groups: [
            { name: 'translations', test: /[\\/]src[\\/](messages|reasons)\.ts$/ },
            { name: 'validation', test: /[\\/]node_modules[\\/]zod[\\/]/ },
          ],
        },
      },
    },
  },
  define: { __TIMINGS__: JSON.stringify(historicalTimings()) },
})
