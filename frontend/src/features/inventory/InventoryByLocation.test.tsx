import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, delay, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { authenticateAs } from '../../test/auth'
import { INVENTORY, LOCATIONS, page } from '../../test/fixtures'
import { api, errorResponse } from '../../test/handlers'
import { renderApp } from '../../test/renderApp'
import { server } from '../../test/server'

function mockInventory(respond?: (params: URLSearchParams) => Response | Promise<Response>) {
  const calls: URLSearchParams[] = []
  server.use(
    http.get(api('/api/locations/'), () => HttpResponse.json(page(LOCATIONS))),
    http.get(api('/api/inventory/'), ({ request }) => {
      const params = new URL(request.url).searchParams
      calls.push(params)
      if (respond) {
        return respond(params)
      }
      const locationId = Number(params.get('location_id'))
      const rows = locationId
        ? INVENTORY.filter((row) => row.location.id === locationId)
        : INVENTORY
      return HttpResponse.json(page(rows))
    }),
  )
  return calls
}

describe('página Inventario', () => {
  it('lista todas las ubicaciones con su columna y las filas con 0 unidades', async () => {
    authenticateAs()
    mockInventory()
    renderApp(['/inventory'])

    const table = await screen.findByRole('table', { name: 'Existencias' })
    expect(within(table).getByRole('columnheader', { name: 'Ubicación' })).toBeInTheDocument()
    const rows = within(table).getAllByRole('row')
    expect(rows).toHaveLength(4)
    expect(within(rows[3]).getByText("Women's Tights, M")).toBeInTheDocument()
    // Columnas: número, producto, ubicación, cantidad…
    expect(within(rows[3]).getAllByRole('cell')[3]).toHaveTextContent(/^0$/)
    expect(within(rows[1]).getByRole('link', { name: 'Mountain-100 Black, 42' })).toHaveAttribute(
      'href',
      '/products/776',
    )
    expect(screen.getByText('Histórico')).toBeInTheDocument()
  })

  it('filtra por ubicación y oculta la columna redundante', async () => {
    const user = userEvent.setup()
    authenticateAs()
    const calls = mockInventory()
    renderApp(['/inventory'])

    await screen.findByRole('table', { name: 'Existencias' })
    await user.click(screen.getByRole('combobox', { name: 'Ubicación' }))
    await user.click(await screen.findByRole('option', { name: 'Final Assembly' }))

    await waitFor(() => expect(calls.at(-1)?.get('location_id')).toBe('60'))
    expect(await screen.findByText(/Final Assembly: 1 producto registrado/)).toBeInTheDocument()
    const table = screen.getByRole('table', { name: 'Existencias' })
    expect(within(table).queryByRole('columnheader', { name: 'Ubicación' })).not.toBeInTheDocument()
    expect(within(table).getAllByRole('row')).toHaveLength(2)
  })

  it('lee la ubicación de la URL', async () => {
    authenticateAs()
    const calls = mockInventory()
    renderApp(['/inventory?location=7'])

    await screen.findByRole('table', { name: 'Existencias' })
    expect(calls[0].get('location_id')).toBe('7')
    expect(await screen.findByRole('combobox', { name: 'Ubicación' })).toHaveTextContent(
      'Finished Goods Storage',
    )
  })

  it('muestra el estado vacío de una ubicación sin existencias', async () => {
    authenticateAs()
    mockInventory(() => HttpResponse.json(page([])))
    renderApp(['/inventory?location=50'])

    expect(
      await screen.findByText('No hay existencias registradas en Subassembly.'),
    ).toBeInTheDocument()
  })

  it('muestra la carga y el error con reintento', async () => {
    const user = userEvent.setup()
    authenticateAs()
    let fail = true
    mockInventory(async () => {
      if (fail) {
        return errorResponse('error', 'No se pudieron leer las existencias.', 500)
      }
      await delay(50)
      return HttpResponse.json(page(INVENTORY))
    })
    renderApp(['/inventory'])

    expect(await screen.findByText('No se pudieron leer las existencias.')).toBeInTheDocument()
    fail = false
    await user.click(screen.getByRole('button', { name: 'Reintentar' }))
    expect(await screen.findByLabelText('Cargando existencias')).toBeInTheDocument()
    expect(await screen.findByRole('table', { name: 'Existencias' })).toBeInTheDocument()
  })

  it('sigue mostrando todas las existencias si fallan las ubicaciones', async () => {
    authenticateAs()
    mockInventory()
    server.use(http.get(api('/api/locations/'), () => errorResponse('error', 'Fallo.', 500)))
    renderApp(['/inventory'])

    expect(await screen.findByRole('table', { name: 'Existencias' })).toBeInTheDocument()
    expect(
      await screen.findByText('No se pudieron cargar las ubicaciones; se muestran todas.'),
    ).toBeInTheDocument()
  })
})
