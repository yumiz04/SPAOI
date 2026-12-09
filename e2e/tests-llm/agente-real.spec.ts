import { expect, type Page, test } from '@playwright/test'

// Prueba de humo del agente con el LLM real: dos preguntas, una por cada fuente de verdad
// (AdventureWorks y documentos RAG). Las comprobaciones toleran la redacción libre del
// modelo, pero exigen la herramienta correcta, el dato y la fuente.

async function ask(page: Page, question: string) {
  const reply = page.waitForResponse(
    (r) => new URL(r.url()).pathname === '/api/agent/chat/' && r.request().method() === 'POST',
    { timeout: 0 },
  )
  await page.getByLabel('Mensaje para el asistente').fill(question)
  await page.getByLabel('Mensaje para el asistente').press('Enter')
  const response = await reply
  expect(response.status(), 'el agente respondió sin error').toBe(200)
}

test('agente con LLM real: datos operativos y políticas con fuente', async ({ page }) => {
  const conversation = page.getByLabel('Conversación con el asistente')

  await test.step('Inicia sesión y abre el asistente', async () => {
    await page.goto('/login')
    await page.getByLabel('Usuario').fill(process.env.E2E_USERNAME ?? '')
    await page.getByRole('textbox', { name: 'Contraseña' }).fill(process.env.E2E_PASSWORD ?? '')
    await page.getByRole('button', { name: 'Ingresar' }).click()
    await expect(page).toHaveURL(/\/dashboard$/)
    await page.getByRole('link', { name: 'Asistente' }).click()
    await expect(page).toHaveURL(/\/assistant/)
  })

  await test.step('Dato operativo: busca un producto en AdventureWorks', async () => {
    await ask(page, 'Busca el producto «Water Bottle - 30 oz.» y dime cuál es su ID de producto.')
    await expect(conversation.getByText('buscar_productos', { exact: true })).toBeVisible()
    await expect(conversation.getByText(/\b870\b/).first()).toBeVisible()
    await expect(conversation.getByText(/AdventureWorks/).first()).toBeVisible()
  })

  await test.step('Política: responde desde los documentos RAG y los cita', async () => {
    await ask(
      page,
      'Según las políticas de inventario, ¿cuántos días antes de caducar se genera la alerta de un lote?',
    )
    await expect(
      conversation.getByText('buscar_politicas_inventario', { exact: true }),
    ).toBeVisible()
    await expect(conversation.getByText(/30 días/).first()).toBeVisible()
    await expect(conversation.getByText(/Documentos SPAOI:.*politica_caducidad/)).toBeVisible()
  })
})
