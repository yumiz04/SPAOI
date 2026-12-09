import { defineConfig, devices } from '@playwright/test'

// Pruebas E2E sobre el stack levantado con Docker Compose (H29). Requisitos y
// comandos en docs/architecture/pruebas_e2e_seguridad.md.
export default defineConfig({
  testDir: './tests',
  globalSetup: './global-setup.ts',
  // El flujo crítico depende de una sesión y de un estado del servidor: en serie.
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 60_000,
  expect: { timeout: 15_000 },
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: process.env.E2E_BASE_URL ?? 'http://localhost:5173',
    locale: 'es-MX',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
})
