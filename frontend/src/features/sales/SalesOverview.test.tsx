import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { authenticateAs } from '../../test/auth'
import { MOUNTAIN, SALES, SALES_TREND, page } from '../../test/fixtures'
import { api, errorResponse } from '../../test/handlers'
import { renderApp } from '../../test/renderApp'
import { server } from '../../test/server'

const QUARTER = '/sales?from=2014-04-01&to=2014-06-30'

function mockSales(options: { trend?: () => Response; list?: () => Response } = {}) {
  const trendCalls: URLSearchParams[] = []
  const listCalls: URLSearchParams[] = []
  server.use(
    http.get(api('/api/products/'), () => HttpResponse.json(page([MOUNTAIN]))),
    http.get(api('/api/sales/trend/'), ({ request }) => {
      trendCalls.push(new URL(request.url).searchParams)
      return options.trend?.() ?? HttpResponse.json(SALES_TREND)
    }),
    http.get(api('/api/sales/'), ({ request }) => {
      listCalls.push(new URL(request.url).searchParams)
      return options.list?.() ?? HttpResponse.json(page(SALES))
    }),
  )
  return { trendCalls, listCalls }
}

describe('página Ventas', () => {
  it('dibuja una columna por mes con ventas y deja vacío el mes sin registros', async () => {
    authenticateAs()
    mockSales()
    renderApp([QUARTER])

    const chart = await screen.findByRole('img', { name: 'Unidades vendidas por mes' })
    expect(chart.querySelectorAll('path')).toHaveLength(2)
    expect(
      within(chart).getByLabelText(/abr 2014: 5,313 unidades, 2,115 pedidos/),
    ).toBeInTheDocument()
    expect(within(chart).getByLabelText(/may 2014: sin ventas registradas/)).toBeInTheDocument()
    // Sólo el máximo lleva etiqueta directa.
    expect(within(chart).getByText('5,313')).toBeInTheDocument()
    expect(within(chart).queryByText('2,130')).not.toBeInTheDocument()
  })

  it('ofrece la misma información en tabla', async () => {
    const user = userEvent.setup()
    authenticateAs()
    mockSales()
    renderApp([QUARTER])

    await screen.findByRole('img', { name: 'Unidades vendidas por mes' })
    await user.click(screen.getByRole('button', { name: 'Tabla' }))

    const table = screen.getByRole('table', { name: 'Unidades vendidas por mes' })
    const rows = within(table).getAllByRole('row')
    expect(rows).toHaveLength(4)
    expect(within(rows[1]).getByText('5,313')).toBeInTheDocument()
    expect(within(rows[2]).getByText('Sin ventas registradas')).toBeInTheDocument()
  })

  it('lista las ventas por producto sin convertir monedas', async () => {
    authenticateAs()
    const { trendCalls, listCalls } = mockSales()
    renderApp([QUARTER])

    const table = await screen.findByRole('table', { name: 'Ventas por producto' })
    expect(within(table).getAllByRole('row')).toHaveLength(3)
    expect(within(table).getByText('44.91')).toBeInTheDocument()
    expect(screen.getByText(/en la moneda de cada pedido y no\s+se convierte/)).toBeInTheDocument()
    expect(trendCalls[0].get('date_from')).toBe('2014-04-01')
    expect(listCalls[0].get('date_to')).toBe('2014-06-30')
    expect(trendCalls[0].has('product_id')).toBe(false)
  })

  it('usa por defecto el último año con ventas y filtra por producto', async () => {
    const user = userEvent.setup()
    authenticateAs()
    const { trendCalls, listCalls } = mockSales()
    renderApp(['/sales'])

    await screen.findByRole('img', { name: 'Unidades vendidas por mes' })
    expect(trendCalls[0].get('date_from')).toBe('2013-07-01')
    expect(trendCalls[0].get('date_to')).toBe('2014-06-30')

    await user.type(screen.getByRole('combobox', { name: 'Producto (opcional)' }), 'moun')
    await user.click(await screen.findByRole('option', { name: /Mountain-100 Black, 42/ }))
    await waitFor(() => expect(trendCalls.at(-1)?.get('product_id')).toBe('776'))
    expect(listCalls.at(-1)?.get('product_id')).toBe('776')
  })

  it('no consulta con un periodo inválido', async () => {
    authenticateAs()
    const { trendCalls } = mockSales()
    renderApp([QUARTER])

    await screen.findByRole('img', { name: 'Unidades vendidas por mes' })
    const before = trendCalls.length
    fireEvent.change(screen.getByLabelText('Desde'), { target: { value: '2012-01-01' } })

    expect(await screen.findAllByText(/El periodo máximo es de 366 días/)).not.toHaveLength(0)
    expect(trendCalls).toHaveLength(before)
  })

  it('muestra vacío y error por sección', async () => {
    authenticateAs()
    mockSales({
      trend: () => HttpResponse.json({ ...SALES_TREND, results: [] }),
      list: () => errorResponse('error', 'No se pudieron leer las ventas.', 500),
    })
    renderApp([QUARTER])

    expect(
      await screen.findByText('No hay ventas registradas en el periodo seleccionado.'),
    ).toBeInTheDocument()
    expect(await screen.findByText('No se pudieron leer las ventas.')).toBeInTheDocument()
  })
})
