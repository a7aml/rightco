import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // One address for the page and the API, as online, so the refresh cookie works.
  server: { proxy: { '/api': 'http://localhost:8000' } },
  // The demo has its own file, so its text can be read at /demo without JavaScript.
  build: { rolldownOptions: { input: ['index.html', 'demo/index.html'] } },
  test: { environment: 'jsdom' },
})
