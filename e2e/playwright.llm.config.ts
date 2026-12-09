import { defineConfig } from '@playwright/test'

import base from './playwright.config'

// Prueba de humo con el LLM real del `.env` (gemini, ollama u openrouter). Es manual y
// gasta cuota: solo envía dos mensajes al agente. No forma parte de `npm test`.
// Detalle en docs/architecture/pruebas_e2e_seguridad.md.
export default defineConfig({
  ...base,
  testDir: './tests-llm',
  globalSetup: './global-setup-llm.ts',
  // Cada respuesta pasa por el LLM: con Ollama local puede tardar minutos.
  timeout: Number(process.env.E2E_LLM_TIMEOUT_MS ?? 600_000),
  reporter: [['list']],
})
