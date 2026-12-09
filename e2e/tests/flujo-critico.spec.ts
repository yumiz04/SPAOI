import { expect, test } from '@playwright/test'

// Flujo de 10 pasos de la §14.4 de la especificación, en una sola sesión.
test('flujo crítico: sesión, consultas, riesgos, asistente y cierre de sesión', async ({
  page,
}) => {
  const username = process.env.E2E_USERNAME ?? ''
  const password = process.env.E2E_PASSWORD ?? ''

  await test.step('1. El usuario inicia sesión', async () => {
    await page.goto('/login')
    await page.getByLabel('Usuario').fill(username)
    await page.getByRole('textbox', { name: 'Contraseña' }).fill(password)
    await page.getByRole('button', { name: 'Ingresar' }).click()
    await expect(page).toHaveURL(/\/dashboard$/)
  })

  await test.step('2. Accede al dashboard', async () => {
    await expect(page.getByLabel(/^Indicador:/).first()).toBeVisible()
  })

  await test.step('3. Consulta productos y existencias', async () => {
    await page.getByRole('link', { name: 'Productos' }).click()
    await expect(page).toHaveURL(/\/products/)
    await page.getByLabel('Buscar').fill('Water Bottle')
    const product = page.getByRole('link', { name: /Water Bottle - 30 oz\./ }).first()
    await expect(product).toBeVisible()
    await product.click()
    await expect(page).toHaveURL(/\/products\/870$/)
    await expect(page.getByLabel('Existencias por ubicación')).toBeVisible()
  })

  await test.step('4. Filtra movimientos por periodo', async () => {
    await page.goto('/movements?product=870')
    // Cada fecha se sincroniza con su consulta a la API: solo entonces el
    // componente tiene el valor nuevo y se puede cambiar la siguiente fecha.
    const movements = (params: string) =>
      page.waitForResponse((r) => r.url().includes('/api/movements/') && r.url().includes(params))
    const fromChanged = movements('date_from=2014-04-01')
    await page.getByLabel('Desde').fill('2014-04-01')
    expect((await fromChanged).status()).toBe(200)
    const toChanged = movements('date_from=2014-04-01&date_to=2014-04-30')
    await page.getByLabel('Hasta').fill('2014-04-30')
    expect((await toChanged).status()).toBe(200)
    await expect(page).toHaveURL(/from=2014-04-01.*to=2014-04-30|to=2014-04-30.*from=2014-04-01/)
    await expect(page.getByRole('table', { name: 'Movimientos' })).toBeVisible()
  })

  await test.step('5. Consulta alertas de riesgo', async () => {
    const response = page.waitForResponse((r) => new URL(r.url()).pathname === '/api/risks/')
    await page.getByRole('link', { name: 'Riesgos' }).click()
    expect((await response).status()).toBe(200)
    await expect(
      page
        .getByRole('table', { name: 'Evaluaciones de riesgo' })
        .or(page.getByText(/no hay evaluaciones/i)),
    ).toBeVisible()
  })

  await test.step('6. Abre el asistente', async () => {
    await page.getByRole('link', { name: 'Asistente' }).click()
    await expect(page).toHaveURL(/\/assistant/)
  })

  const answer = page.getByLabel('Conversación con el asistente')

  await test.step('7. Envía una pregunta', async () => {
    await page.getByLabel('Mensaje para el asistente').fill('Water Bottle')
    await page.getByLabel('Mensaje para el asistente').press('Enter')
  })

  await test.step('8. El agente ejecuta una herramienta', async () => {
    await expect(answer.getByText('Herramientas usadas')).toBeVisible()
    await expect(answer.getByText('buscar_productos')).toBeVisible()
  })

  await test.step('9. Se presenta una respuesta basada en datos', async () => {
    await expect(answer.getByText(/Encontré \d+ productos/)).toBeVisible()
    await expect(answer.getByText(/Water Bottle - 30 oz\./)).toBeVisible()
    await expect(answer.getByText(/AdventureWorks · production\.product/).first()).toBeVisible()
  })

  await test.step('10. El usuario cierra sesión', async () => {
    await page.getByLabel('Menú de usuario').click()
    await page.getByRole('menuitem', { name: 'Cerrar sesión' }).click()
    await expect(page).toHaveURL(/\/login/)
    await page.goto('/dashboard')
    await expect(page).toHaveURL(/\/login/)
  })
})
