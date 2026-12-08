import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { api, TEST_PASSWORD, TEST_USER } from '../../test/handlers'
import { renderApp } from '../../test/renderApp'
import { server } from '../../test/server'

async function fillAndSubmit(
  user: ReturnType<typeof userEvent.setup>,
  password: string = TEST_PASSWORD,
) {
  await user.type(await screen.findByLabelText(/usuario/i), TEST_USER.username)
  await user.type(screen.getByLabelText(/^contraseña/i), password)
  await user.click(screen.getByRole('button', { name: 'Ingresar' }))
}

describe('flujo de sesión', () => {
  it('redirige a /login a un visitante anónimo', async () => {
    renderApp(['/dashboard'])

    expect(await screen.findByRole('heading', { name: 'SPAOI' })).toBeInTheDocument()
    expect(screen.getByLabelText(/usuario/i)).toBeInTheDocument()
  })

  it('inicia sesión y muestra el dashboard con el usuario actual', async () => {
    const user = userEvent.setup()
    renderApp(['/login'])

    await fillAndSubmit(user)

    expect(await screen.findByRole('heading', { name: 'Dashboard' })).toBeInTheDocument()
    expect(screen.getByText('Ana Lista')).toBeInTheDocument()
  })

  it('muestra el error del backend con credenciales inválidas', async () => {
    const user = userEvent.setup()
    renderApp(['/login'])

    await fillAndSubmit(user, 'incorrecta')

    expect(await screen.findByRole('alert')).toHaveTextContent('Credenciales inválidas.')
    expect(screen.queryByRole('heading', { name: 'Dashboard' })).not.toBeInTheDocument()
  })

  it('vuelve a la ruta pedida después del login', async () => {
    const user = userEvent.setup()
    renderApp(['/movements'])

    await fillAndSubmit(user)

    expect(await screen.findByRole('heading', { name: 'Movimientos' })).toBeInTheDocument()
  })

  it('exige usuario y contraseña antes de llamar al backend', async () => {
    const user = userEvent.setup()
    renderApp(['/login'])

    await user.click(await screen.findByRole('button', { name: 'Ingresar' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Ingresa tu usuario y tu contraseña.',
    )
  })

  it('cierra la sesión y vuelve al login', async () => {
    let logoutCalls = 0
    server.use(
      http.get(api('/api/auth/me/'), () => HttpResponse.json(TEST_USER)),
      http.post(api('/api/auth/logout/'), () => {
        logoutCalls += 1
        return new HttpResponse(null, { status: 204 })
      }),
    )
    const user = userEvent.setup()
    renderApp(['/dashboard'])

    expect(await screen.findByRole('heading', { name: 'Dashboard' })).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Menú de usuario' }))
    await user.click(await screen.findByRole('menuitem', { name: 'Cerrar sesión' }))

    expect(await screen.findByRole('heading', { name: 'SPAOI' })).toBeInTheDocument()
    await waitFor(() => expect(logoutCalls).toBe(1))
  })
})
