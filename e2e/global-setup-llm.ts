import { backend, prepareUser } from './global-setup'

// Prepara el stack para la prueba de humo con el LLM real:
// 1. Comprueba que el backend NO usa `fake` (esta prueba verifica el proveedor real).
// 2. Carga los documentos base para RAG (idempotente: si no cambiaron, no reindexa).
// 3. Crea o actualiza el usuario analista, igual que el flujo E2E determinista.
export default function globalSetup() {
  const provider = backend(['printenv', 'LLM_PROVIDER']).trim()
  if (!provider || provider === 'fake') {
    throw new Error(
      'La prueba con LLM real necesita un proveedor real en el backend (LLM_PROVIDER de .env). ' +
        'Si lo levantaste con fake para el flujo E2E, vuelve a tu configuración con: ' +
        'docker compose up -d backend',
    )
  }
  const embeddings = backend(['printenv', 'EMBEDDING_PROVIDER']).trim() || 'local'
  console.log(`LLM: ${provider} · embeddings: ${embeddings} · 2 mensajes al agente`)
  backend(['python', 'manage.py', 'load_base_documents'])
  prepareUser()
}
