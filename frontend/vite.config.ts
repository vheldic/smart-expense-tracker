// Vite-Konfiguration (ADR-011, ADR-016, ADR-024).
// Doku: https://vite.dev/config/server-options.html#server-proxy
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

const BACKEND = 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [vue()],
  // Das Backend liefert dist/ unter "/" aus (ADR-016).
  base: '/',
  server: {
    // Nur lokal erreichbar (ADR-024).
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    proxy: {
      // changeOrigin: Host-Header wird auf 127.0.0.1:8000 gesetzt,
      // damit die Host-Prüfung des Backends (ADR-024) im Dev-Betrieb greift.
      '/api': { target: BACKEND, changeOrigin: true },
      '/health': { target: BACKEND, changeOrigin: true },
    },
  },
  preview: {
    host: '127.0.0.1',
  },
  build: {
    outDir: 'dist',
    emptyOutDir: true,
    // Lokal ausgeliefert (ADR-016), ~210 kB gzip – PrimeVue DataTable/DatePicker sind groß.
    // Code-Splitting lohnt für eine einzige Seite nicht.
    chunkSizeWarningLimit: 1200,
  },
})
