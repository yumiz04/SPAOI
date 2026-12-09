import { expect, test } from '@playwright/test'

// Comprobaciones de seguridad de la §14.5 desde el navegador (H29). El resto de la
// §14.5 está en backend/apps/core/tests/test_security.py.

test('un usuario anónimo es enviado al inicio de sesión', async ({ page }) => {
  for (const path of ['/dashboard', '/assistant', '/admin']) {
    await page.goto(path)
    await expect(page).toHaveURL(/\/login/)
  }
})

test('la API rechaza solicitudes anónimas y sin token CSRF', async ({ request }) => {
  const anonymous = await request.get('/api/products/')
  expect([401, 403]).toContain(anonymous.status())

  const withoutCsrf = await request.post('/api/agent/chat/', { data: { message: 'Hola' } })
  expect([401, 403]).toContain(withoutCsrf.status())
  const body = await withoutCsrf.text()
  expect(body).not.toContain('Traceback')
})

test('el código que recibe el navegador no contiene claves de LLM', async ({ page }) => {
  const scripts: string[] = []
  page.on('response', async (response) => {
    if (response.request().resourceType() === 'script' && response.ok()) {
      scripts.push(await response.text())
    }
  })
  await page.goto('/login')
  await page.waitForLoadState('networkidle')

  expect(scripts.length).toBeGreaterThan(0)
  const code = scripts.join('\n')
  for (const pattern of [/AIza[0-9A-Za-z_-]{20,}/, /sk-or-v1-[0-9a-f]{20,}/, /sk-[A-Za-z0-9]{32,}/]) {
    expect(code).not.toMatch(pattern)
  }
  for (const name of ['GEMINI_API_KEY', 'OPENROUTER_API_KEY']) {
    expect(code).not.toContain(name)
  }
})
