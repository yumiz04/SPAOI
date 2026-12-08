import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { authenticateAs } from '../../test/auth'
import { MOUNTAIN, MOVEMENTS, WATER_BOTTLE_DETAIL, page } from '../../test/fixtures'
import { api, errorResponse } from '../../test/handlers'
import { renderApp } from '../../test/renderApp'
import { server } from '../../test/server'

function mockMovements(respond: () => Response = () => HttpResponse.json(page(MOVEMENTS))) {
  const calls: URLSearchParams[] = []
  server.use(
    http.get(api('/api/products/'), () => HttpResponse.json(page([MOUNTAIN]))),
    http.get(api('/api/products/870/'), () => HttpResponse.json(WATER_BOTTLE_DETAIL)),
    http.get(api('/api/products/776/'), () =>
      HttpResponse.json({ ...WATER_BOTTLE_DETAIL, ...MOUNTAIN }),
    ),
    http.get(api('/api/movements/'), ({ request }) => {
      calls.push(new URL(request.url).searchParams)
      return respond()
    }),
  )
  return calls
}

describe('página Movimientos', () => {
  it('pide un producto antes de consultar', async () => {
    authenticateAs()
    const calls = mockMovements()
    renderApp(['/movements'])

    expect(
      await screen.findByText(/Selecciona un producto para consultar sus movimientos/),
    ).toBeInTheDocument()
    expect(calls).toHaveLength(0)
  })

  it('consulta el producto y el periodo de la URL y muestra la dirección', async () => {
    authenticateAs()
    const calls = mockMovements()
    renderApp(['/movements?product=870&from=2014-01-01&to=2014-06-30'])

    const table = await screen.findByRole('table', { name: 'Movimientos' })
    expect(calls[0].get('product_id')).toBe('870')
    expect(calls[0].get('date_from')).toBe('2014-01-01')
    expect(calls[0].get('date_to')).toBe('2014-06-30')
    const rows = within(table).getAllByRole('row')
    expect(within(rows[1]).getByText('Salida por venta')).toBeInTheDocument()
    expect(within(rows[1]).getByText('Salida')).toBeInTheDocument()
    expect(within(rows[2]).getByText('Entrada')).toBeInTheDocument()
    expect(within(rows[2]).getByText('4009-8831')).toBeInTheDocument()
    expect(screen.getByText(/no registra ubicación ni\s+saldo/)).toBeInTheDocument()
    expect(await screen.findByRole('combobox', { name: 'Producto' })).toHaveValue(
      'WB-H098 · Water Bottle - 30 oz.',
    )
  })

  it('usa por defecto el último año del histórico', async () => {
    authenticateAs()
    const calls = mockMovements()
    renderApp(['/movements?product=870'])

    await screen.findByRole('table', { name: 'Movimientos' })
    expect(calls[0].get('date_from')).toBe('2013-08-03')
    expect(calls[0].get('date_to')).toBe('2014-08-03')
  })

  it('valida el periodo sin llamar a la API', async () => {
    authenticateAs()
    const calls = mockMovements()
    renderApp(['/movements?product=870'])

    await screen.findByRole('table', { name: 'Movimientos' })
    const before = calls.length
    fireEvent.change(screen.getByLabelText('Hasta'), { target: { value: '2013-01-01' } })

    expect(
      await screen.findAllByText(/La fecha final no puede ser anterior a la inicial/),
    ).not.toHaveLength(0)
    expect(calls).toHaveLength(before)

    fireEvent.change(screen.getByLabelText('Desde'), { target: { value: '2011-01-01' } })
    fireEvent.change(screen.getByLabelText('Hasta'), { target: { value: '2014-01-01' } })
    expect(await screen.findAllByText(/El periodo máximo es de 366 días/)).not.toHaveLength(0)
    expect(calls).toHaveLength(before)
  })

  it('elige el producto con el buscador', async () => {
    const user = userEvent.setup()
    authenticateAs()
    const calls = mockMovements()
    renderApp(['/movements'])

    await user.type(await screen.findByRole('combobox', { name: 'Producto' }), 'moun')
    await user.click(await screen.findByRole('option', { name: /Mountain-100 Black, 42/ }))

    await waitFor(() => expect(calls.at(-1)?.get('product_id')).toBe('776'))
  })

  it('muestra el estado vacío y el error con reintento', async () => {
    const user = userEvent.setup()
    authenticateAs()
    let mode: 'error' | 'empty' = 'error'
    mockMovements(() =>
      mode === 'error'
        ? errorResponse('error', 'No se pudieron leer los movimientos.', 500)
        : HttpResponse.json(page([])),
    )
    renderApp(['/movements?product=870'])

    expect(await screen.findByText('No se pudieron leer los movimientos.')).toBeInTheDocument()
    mode = 'empty'
    await user.click(screen.getByRole('button', { name: 'Reintentar' }))
    expect(
      await screen.findByText('No hay movimientos de este producto en el periodo seleccionado.'),
    ).toBeInTheDocument()
  })
})
