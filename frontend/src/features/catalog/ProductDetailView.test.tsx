import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, delay, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { authenticateAs } from '../../test/auth'
import { CATEGORIES, INVENTORY, MOUNTAIN, MOUNTAIN_DETAIL, page } from '../../test/fixtures'
import { api, errorResponse } from '../../test/handlers'
import { renderApp } from '../../test/renderApp'
import { server } from '../../test/server'

const MOUNTAIN_ROWS = INVENTORY.filter((row) => row.product.id === 776)

function mockDetail(inventory: () => Response | Promise<Response>) {
  server.use(
    http.get(api('/api/products/776/'), () => HttpResponse.json(MOUNTAIN_DETAIL)),
    http.get(api('/api/inventory/'), ({ request }) => {
      expect(new URL(request.url).searchParams.get('product_id')).toBe('776')
      return inventory()
    }),
  )
}

describe('detalle de producto', () => {
  it('muestra la ficha y las existencias por ubicación en barras', async () => {
    authenticateAs()
    mockDetail(() => HttpResponse.json(page(MOUNTAIN_ROWS)))
    renderApp(['/products/776'])

    expect(
      await screen.findByRole('heading', { name: 'Mountain-100 Black, 42' }),
    ).toBeInTheDocument()
    expect(screen.getByText('BK-M82B-42')).toBeInTheDocument()
    expect(screen.getByText('Stock de seguridad').nextSibling).toHaveTextContent('100')

    const bars = await screen.findAllByRole('progressbar', { name: /unidades/ })
    expect(bars.map((bar) => bar.getAttribute('aria-label'))).toEqual([
      'Finished Goods Storage: 78 unidades',
      'Final Assembly: 116 unidades',
    ])
    // La barra mayor es el 100 % y las demás son proporcionales.
    expect(bars[1]).toHaveAttribute('aria-valuenow', '100')
    expect(bars[0]).toHaveAttribute('aria-valuenow', String(Math.round((78 / 116) * 100)))
    expect(screen.getByTestId('stock-total')).toHaveTextContent('194 unidades')
    expect(screen.getByText('Cálculo')).toBeInTheDocument()
    expect(screen.getAllByText('Histórico').length).toBeGreaterThan(0)
  })

  it('distingue «sin existencias registradas» de stock cero', async () => {
    authenticateAs()
    mockDetail(() => HttpResponse.json(page([])))
    renderApp(['/products/776'])

    expect(
      await screen.findByText(/no tiene existencias registradas para este producto/),
    ).toBeInTheDocument()
    expect(screen.queryByRole('progressbar')).not.toBeInTheDocument()
  })

  it('muestra la carga y el error de existencias sin ocultar la ficha', async () => {
    const user = userEvent.setup()
    authenticateAs()
    let fail = true
    mockDetail(async () => {
      if (fail) {
        return errorResponse('error', 'No se pudieron leer las existencias.', 500)
      }
      await delay(50)
      return HttpResponse.json(page(MOUNTAIN_ROWS))
    })
    renderApp(['/products/776'])

    expect(await screen.findByText('No se pudieron leer las existencias.')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Mountain-100 Black, 42' })).toBeInTheDocument()

    fail = false
    await user.click(screen.getByRole('button', { name: 'Reintentar' }))
    expect(await screen.findByLabelText('Cargando existencias')).toBeInTheDocument()
    expect(await screen.findAllByRole('progressbar', { name: /unidades/ })).toHaveLength(2)
  })

  it('indica cuando el producto no existe', async () => {
    authenticateAs()
    server.use(
      http.get(api('/api/products/999/'), () => errorResponse('not_found', 'No encontrado.', 404)),
    )
    renderApp(['/products/999'])

    expect(
      await screen.findByText('No existe un producto con el identificador 999.'),
    ).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Volver a productos' })).toHaveAttribute(
      'href',
      '/products',
    )
  })

  it('rechaza un identificador no numérico sin llamar a la API', async () => {
    authenticateAs()
    renderApp(['/products/abc'])

    expect(
      await screen.findByText('El identificador de producto no es válido.'),
    ).toBeInTheDocument()
  })

  it('vuelve a la tabla conservando los filtros', async () => {
    const user = userEvent.setup()
    authenticateAs()
    mockDetail(() => HttpResponse.json(page(MOUNTAIN_ROWS)))
    server.use(
      http.get(api('/api/categories/'), () => HttpResponse.json(page(CATEGORIES))),
      http.get(api('/api/products/'), () => HttpResponse.json(page([MOUNTAIN]))),
    )
    renderApp(['/products?search=mountain&category=1'])

    const table = await screen.findByRole('table', { name: 'Productos' })
    await user.click(within(table).getByRole('link', { name: 'Mountain-100 Black, 42' }))
    await screen.findByRole('heading', { name: 'Mountain-100 Black, 42' })

    await user.click(screen.getByRole('link', { name: 'Volver a productos' }))
    expect(await screen.findByLabelText('Buscar')).toHaveValue('mountain')
    expect(screen.getByRole('combobox', { name: 'Categoría' })).toHaveTextContent('Bikes')
  })
})
