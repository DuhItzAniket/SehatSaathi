import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'

// base './' lets the same build run inside the Android WebView (Capacitor)
// and in a desktop browser when the PC server serves mobile/dist.
export default defineConfig({
  base: './',
  plugins: [react()],
  build: { outDir: 'dist', target: 'es2020', sourcemap: false, chunkSizeWarningLimit: 900 },
  server: {
    host: '127.0.0.1',
    port: 5174,
    strictPort: true,
    proxy: { '/api': 'http://127.0.0.1:8790' },
  },
  test: { environment: 'jsdom', setupFiles: ['./src/test-setup.ts'], globals: true },
})
