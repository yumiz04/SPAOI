import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { authenticateAs } from '../../test/auth'
import { LOCATIONS, LOTS, page } from '../../test/fixtures'
import { api, errorResponse } from '../../test/handlers'
import { renderApp } from '../../test/renderApp'
import { server } from '../../test/server'

function mockLots(respond: () => Response = () => HttpResponse.json(page(LOTS))) {
  const calls: URLSearchParams[] = []
  server.use(
    http.get(api('/api/locations/'), () => HttpResponse.json(page(LOCATIONS))),
    http.get(api('/api/lots/'), ({ request }) => {
      calls.push(new URL(request.url).searchParams)
      return respond()
    }),
  )
  return calls
}

describe('página Lotes', () => {
  it('resalta los lotes próximos a caducar y los caducados', async () => {
    authenticateAs()
    mockLots()
    renderApp(['/lots'])

    const table = await screen.findByRole('table', { name: 'Lotes' })
    const rows = within(table).getAllByRole('row').slice(1)
    expect(rows.map((row) => row.getAttribute('data-expiry'))).toEqual([
      'caducado',
      'proximo',
      'vigente',
      'sin_caducidad',
    ])
    expect(within(rows[0]).getByText('Caducado')).toBeInTheDocument()
    expect(within(rows[0]).getByText('Hace 2 días')).toBeInTheDocument()
    expect(within(rows[1]).getByText('Caduca pronto')).toBeInTheDocument()
    expect(within(rows[1]).getByText('En 5 días')).toBeInTheDocument()
    // El resaltado no depende sólo del color: icono, texto y estilo de fila.
    expect(within(rows[1]).getByTestId('WarningAmberIcon')).toBeInTheDocument()
    const highlighted = getComputedStyle(rows[1]).backgroundColor
    expect(highlighted).not.toBe(getComputedStyle(rows[2]).backgroundColor)
  })

  it('no infiere caducidad ni nombres que no existen', async () => {
    authenticateAs()
    mockLots()
    renderApp(['/lots'])

    const table = await screen.findByRole('table', { name: 'Lotes' })
    const row = within(table).getAllByRole('row')[4]
    expect(within(row).getByText('Sin registrar')).toBeInTheDocument()
    expect(within(row).getByText('Sin caducidad registrada')).toBeInTheDocument()
    expect(within(row).getByText('No disponible en el catálogo')).toBeInTheDocument()
    expect(screen.getAllByText('Cálculo').length).toBeGreaterThan(0)
  })

  it('filtra por estado de caducidad y ubicación', async () => {
    const user = userEvent.setup()
    authenticateAs()
    const calls = mockLots()
    renderApp(['/lots'])

    await screen.findByRole('table', { name: 'Lotes' })
    await user.click(screen.getByRole('combobox', { name: 'Caducidad' }))
    await user.click(await screen.findByRole('option', { name: 'Caducan pronto' }))
    await waitFor(() => expect(calls.at(-1)?.get('expiry_status')).toBe('proximo'))

    await user.click(screen.getByRole('combobox', { name: 'Ubicación' }))
    await user.click(await screen.findByRole('option', { name: 'Final Assembly' }))
    await waitFor(() => expect(calls.at(-1)?.get('location_id')).toBe('60'))
    expect(calls.at(-1)?.get('expiry_status')).toBe('proximo')
  })

  it('distingue «sin lotes» de «sin resultados» y muestra el error', async () => {
    const user = userEvent.setup()
    authenticateAs()
    let fail = true
    mockLots(() =>
      fail ? errorResponse('error', 'Fallo de lotes.', 500) : HttpResponse.json(page([])),
    )
    renderApp(['/lots'])

    expect(await screen.findByText('Fallo de lotes.')).toBeInTheDocument()
    fail = false
    await user.click(screen.getByRole('button', { name: 'Reintentar' }))
    expect(await screen.findByText('Todavía no hay lotes registrados.')).toBeInTheDocument()
  })
})
