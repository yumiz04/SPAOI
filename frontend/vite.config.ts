import react from '@vitejs/plugin-react'
import { loadEnv } from 'vite'
import { defineConfig } from 'vitest/config'

// En desarrollo, Vite hace proxy de /api hacia Django para que la cookie de
// sesión sea del mismo origen. En Compose el destino es http://backend:8000.
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const apiTarget = env.VITE_API_PROXY_TARGET || 'http://localhost:8000'

  return {
    plugins: [react()],
    server: {
      host: true,
      port: 5173,
      proxy: {
        '/api': {
          target: apiTarget,
          // Se conserva el Host del navegador: Django lo valida contra
          // ALLOWED_HOSTS y el CSRF contra el origen de la SPA.
          changeOrigin: false,
        },
      },
    },
    test: {
      environment: 'jsdom',
      setupFiles: './src/test/setup.ts',
      css: true,
      restoreMocks: true,
      unstubGlobals: true,
    },
  }
})
