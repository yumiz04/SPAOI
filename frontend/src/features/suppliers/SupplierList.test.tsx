import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { authenticateAs } from '../../test/auth'
import { SUPPLIERS, page } from '../../test/fixtures'
import { api, errorResponse } from '../../test/handlers'
import { renderApp } from '../../test/renderApp'
import { server } from '../../test/server'

function mockSuppliers(respond: () => Response = () => HttpResponse.json(page(SUPPLIERS))) {
  const calls: URLSearchParams[] = []
  server.use(
    http.get(api('/api/suppliers/'), ({ request }) => {
      calls.push(new URL(request.url).searchParams)
      return respond()
    }),
  )
  return calls
}

describe('página Proveedores', () => {
  it('muestra los indicadores de entrega declarados e históricos por separado', async () => {
    authenticateAs()
    mockSuppliers()
    renderApp(['/suppliers'])

    const table = await screen.findByRole('table', { name: 'Proveedores' })
    const rows = within(table).getAllByRole('row')
    expect(within(rows[1]).getByText('45.0 días')).toBeInTheDocument()
    expect(within(rows[1]).getByText('25.0 días')).toBeInTheDocument()
    expect(within(rows[1]).getByTitle('Proveedor preferente')).toBeInTheDocument()
    expect(within(rows[2]).getByText('Sin productos enlazados')).toBeInTheDocument()
    expect(within(rows[2]).getByText('Sin órdenes')).toBeInTheDocument()
    expect(within(rows[2]).getByText('Inactivo')).toBeInTheDocument()
    expect(screen.getByText('Histórico')).toBeInTheDocument()
    expect(screen.getByText('Cálculo')).toBeInTheDocument()
    expect(
      within(rows[1]).getByRole('link', { name: 'Órdenes de compra de Green Lake Bike Company' }),
    ).toHaveAttribute('href', '/purchases?vendor=1546')
  })

  it('busca y filtra por vigencia', async () => {
    const user = userEvent.setup()
    authenticateAs()
    const calls = mockSuppliers()
    renderApp(['/suppliers'])

    await screen.findByRole('table', { name: 'Proveedores' })
    await user.type(screen.getByLabelText('Buscar proveedor'), 'green')
    await waitFor(() => expect(calls.at(-1)?.get('search')).toBe('green'))

    await user.click(screen.getByRole('combobox', { name: 'Vigencia' }))
    await user.click(await screen.findByRole('option', { name: 'Inactivos' }))
    await waitFor(() => expect(calls.at(-1)?.get('active')).toBe('false'))
  })

  it('muestra el estado vacío y el error', async () => {
    const user = userEvent.setup()
    authenticateAs()
    let fail = true
    mockSuppliers(() =>
      fail ? errorResponse('error', 'Fallo de proveedores.', 500) : HttpResponse.json(page([])),
    )
    renderApp(['/suppliers'])

    expect(await screen.findByText('Fallo de proveedores.')).toBeInTheDocument()
    fail = false
    await user.click(screen.getByRole('button', { name: 'Reintentar' }))
    expect(
      await screen.findByText('No se encontraron proveedores con esos filtros.'),
    ).toBeInTheDocument()
  })
})
