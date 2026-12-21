// Vitest-Konfiguration (Phase 4, docs/testing.md). Doku: https://vitest.dev/config/
// Übernimmt die Vite-Konfiguration (Vue-Plugin), damit Tests dieselbe Übersetzung der .vue-Dateien nutzen wie der Build.
import { defineConfig, mergeConfig } from 'vitest/config'
import viteConfig from './vite.config.ts'

export default mergeConfig(
  viteConfig,
  defineConfig({
    test: {
      // Leichtgewichtiges DOM für Komponententests: https://vitest.dev/guide/environment
      environment: 'happy-dom',
      include: ['tests/**/*.test.ts'],
      // Setzt die Zeitzone, bevor die Test-Prozesse starten (siehe Datei).
      globalSetup: ['tests/global-setup.ts'],
      restoreMocks: true,
      coverage: {
        provider: 'v8',
        include: ['src/**/*.{ts,vue}'],
        // main.ts: nur App-Start; locale-de.ts: reine Übersetzungstabelle ohne Logik.
        exclude: ['src/main.ts', 'src/locale-de.ts'],
        reporter: ['text', 'html'],
        reportsDirectory: 'coverage',
      },
    },
  }),
)
