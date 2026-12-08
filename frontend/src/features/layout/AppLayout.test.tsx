import { screen } from '@testing-library/react'
import { HttpResponse, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { api, TEST_USER } from '../../test/handlers'
import { renderApp } from '../../test/renderApp'
import { server } from '../../test/server'
import type { AuthUser } from '../auth/types'

function authenticateAs(overrides: Partial<AuthUser>) {
  server.use(
    http.get(api('/api/auth/me/'), () => HttpResponse.json({ ...TEST_USER, ...overrides })),
  )
}

describe('layout principal', () => {
  it('muestra el menú lateral y el usuario actual', async () => {
    authenticateAs({})
    renderApp(['/dashboard'])

    expect(await screen.findByRole('heading', { name: 'Dashboard' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Productos' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Movimientos' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Menú de usuario' })).toHaveTextContent('Ana Lista')
  })

  it('oculta Administración a un analista', async () => {
    authenticateAs({})
    renderApp(['/dashboard'])

    await screen.findByRole('heading', { name: 'Dashboard' })
    expect(screen.queryByRole('link', { name: 'Administración' })).not.toBeInTheDocument()
  })

  it('muestra Administración a un administrador', async () => {
    authenticateAs({ roles: ['administrador'], is_staff: true })
    renderApp(['/dashboard'])

    await screen.findByRole('heading', { name: 'Dashboard' })
    expect(screen.getByRole('link', { name: 'Administración' })).toBeInTheDocument()
  })

  it('deniega /admin a un analista', async () => {
    authenticateAs({})
    renderApp(['/admin'])

    expect(await screen.findByRole('heading', { name: 'Acceso denegado' })).toBeInTheDocument()
  })

  it('permite /admin a un administrador', async () => {
    authenticateAs({ roles: ['administrador'], is_staff: true })
    renderApp(['/admin'])

    expect(await screen.findByRole('heading', { name: 'Administración' })).toBeInTheDocument()
  })
})
