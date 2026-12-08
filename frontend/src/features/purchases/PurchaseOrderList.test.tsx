import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { authenticateAs } from '../../test/auth'
import { PURCHASE_ORDERS, page } from '../../test/fixtures'
import { api, errorResponse } from '../../test/handlers'
import { renderApp } from '../../test/renderApp'
import { server } from '../../test/server'

function mockOrders(respond: () => Response = () => HttpResponse.json(page(PURCHASE_ORDERS))) {
  const calls: URLSearchParams[] = []
  server.use(
    http.get(api('/api/purchase-orders/'), ({ request }) => {
      calls.push(new URL(request.url).searchParams)
      return respond()
    }),
  )
  return calls
}

describe('página Compras', () => {
  it('muestra las órdenes con su estado', async () => {
    authenticateAs()
    mockOrders()
    renderApp(['/purchases'])

    const table = await screen.findByRole('table', { name: 'Órdenes de compra' })
    const rows = within(table).getAllByRole('row')
    expect(rows).toHaveLength(3)
    expect(within(rows[1]).getByText('Aprobada')).toBeInTheDocument()
    expect(within(rows[1]).getByText('16,406.50')).toBeInTheDocument()
    expect(within(rows[2]).getByText('Completa')).toBeInTheDocument()
    expect(screen.getByText('Histórico')).toBeInTheDocument()
  })

  it('filtra las órdenes abiertas y un estado concreto', async () => {
    const user = userEvent.setup()
    authenticateAs()
    const calls = mockOrders()
    renderApp(['/purchases'])

    await screen.findByRole('table', { name: 'Órdenes de compra' })
    await user.click(screen.getByRole('combobox', { name: 'Estado' }))
    await user.click(await screen.findByRole('option', { name: /Abiertas/ }))
    await waitFor(() => expect(calls.at(-1)?.get('pending')).toBe('true'))
    expect(calls.at(-1)?.has('status')).toBe(false)

    await user.click(screen.getByRole('combobox', { name: 'Estado' }))
    await user.click(await screen.findByRole('option', { name: 'Rechazada' }))
    await waitFor(() => expect(calls.at(-1)?.get('status')).toBe('3'))
    expect(calls.at(-1)?.has('pending')).toBe(false)
  })

  it('filtra por el proveedor de la URL y permite quitar el filtro', async () => {
    const user = userEvent.setup()
    authenticateAs()
    const calls = mockOrders()
    renderApp(['/purchases?vendor=1546'])

    await screen.findByRole('table', { name: 'Órdenes de compra' })
    expect(calls[0].get('vendor_id')).toBe('1546')
    const chip = screen.getByText('Proveedor: Green Lake Bike Company').closest('.MuiChip-root')
    await user.click(within(chip as HTMLElement).getByTestId('CancelIcon'))
    await waitFor(() => expect(calls.at(-1)?.has('vendor_id')).toBe(false))
  })

  it('muestra el estado vacío y el error', async () => {
    const user = userEvent.setup()
    authenticateAs()
    let fail = true
    mockOrders(() =>
      fail ? errorResponse('error', 'Fallo de compras.', 500) : HttpResponse.json(page([])),
    )
    renderApp(['/purchases'])

    expect(await screen.findByText('Fallo de compras.')).toBeInTheDocument()
    fail = false
    await user.click(screen.getByRole('button', { name: 'Reintentar' }))
    expect(
      await screen.findByText('No hay órdenes de compra con esos filtros.'),
    ).toBeInTheDocument()
  })
})
