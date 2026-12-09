import { execFileSync } from 'node:child_process'
import { randomBytes } from 'node:crypto'
import { resolve } from 'node:path'

// Prepara el stack de Docker Compose para el flujo E2E:
// 1. Comprueba que el agente usa `fake` con herramientas (respuestas deterministas).
// 2. Crea o actualiza un usuario analista con una contraseña aleatoria de esta ejecución.
// La contraseña viaja a las pruebas por variable de entorno y no se guarda en ningún archivo.

const REPO_ROOT = resolve(import.meta.dirname, '..')

export function backend(args: string[], env: Record<string, string> = {}): string {
  const envFlags = Object.keys(env).flatMap((name) => ['-e', name])
  return execFileSync('docker', ['compose', 'exec', '-T', ...envFlags, 'backend', ...args], {
    cwd: REPO_ROOT,
    env: { ...process.env, ...env },
    encoding: 'utf-8',
  })
}

const CREATE_USER = `
import os
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
user, _ = get_user_model().objects.get_or_create(username=os.environ["E2E_USERNAME"])
user.set_password(os.environ["E2E_PASSWORD"])
user.is_active = True
user.save()
user.groups.set([Group.objects.get(name="analista")])
`

export default function globalSetup() {
  const provider = backend(['printenv', 'LLM_PROVIDER']).trim()
  const tools = backend(['printenv', 'FAKE_LLM_TOOLS']).trim().toLowerCase()
  if (provider !== 'fake' || !['1', 'true', 'yes', 'on'].includes(tools)) {
    throw new Error(
      'El flujo E2E necesita LLM_PROVIDER=fake y FAKE_LLM_TOOLS=true en el backend. ' +
        'Levántalo con: LLM_PROVIDER=fake FAKE_LLM_TOOLS=true docker compose up -d backend',
    )
  }
  prepareUser()
}

// Crea o actualiza el usuario analista con una contraseña aleatoria de esta ejecución.
export function prepareUser() {
  const username = process.env.E2E_USERNAME ?? 'e2e-analista'
  const password = randomBytes(18).toString('base64url')
  backend(['python', 'manage.py', 'setup_roles'])
  backend(['python', 'manage.py', 'shell', '-c', CREATE_USER], {
    E2E_USERNAME: username,
    E2E_PASSWORD: password,
  })
  process.env.E2E_USERNAME = username
  process.env.E2E_PASSWORD = password
}
