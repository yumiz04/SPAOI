import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, delay, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { authenticateAs } from '../../test/auth'
import { ADJUSTABLE_RACE, CATEGORIES, MOUNTAIN, page } from '../../test/fixtures'
import { api, errorResponse } from '../../test/handlers'
import { renderApp } from '../../test/renderApp'
import { server } from '../../test/server'

/** Responde la lista de productos y registra la query string de cada petición. */
function mockProducts(respond: (params: URLSearchParams) => Response | Promise<Response>) {
  const calls: URLSearchParams[] = []
  server.use(
    http.get(api('/api/categories/'), () => HttpResponse.json(page(CATEGORIES))),
    http.get(api('/api/products/'), ({ request }) => {
      const params = new URL(request.url).searchParams
      calls.push(params)
      return respond(params)
    }),
  )
  return calls
}

describe('página Productos', () => {
  it('muestra la tabla con datos históricos y enlaces al detalle', async () => {
    authenticateAs()
    mockProducts(() => HttpResponse.json(page([MOUNTAIN, ADJUSTABLE_RACE])))
    renderApp(['/products'])

    const table = await screen.findByRole('table', { name: 'Productos' })
    const rows = within(table).getAllByRole('row')
    expect(rows).toHaveLength(3)
    expect(within(rows[1]).getByRole('link', { name: 'Mountain-100 Black, 42' })).toHaveAttribute(
      'href',
      '/products/776',
    )
    expect(within(rows[1]).getByText('Bikes / Mountain Bikes')).toBeInTheDocument()
    expect(within(rows[1]).getByText('Fuera de catálogo')).toBeInTheDocument()
    expect(within(rows[2]).getByText('Sin categoría')).toBeInTheDocument()
    expect(within(rows[2]).getByText('En catálogo')).toBeInTheDocument()
    expect(screen.getByText('Histórico')).toBeInTheDocument()
    expect(screen.getByText('1–2 de 2')).toBeInTheDocument()
  })

  it('muestra el estado de carga mientras llega la respuesta', async () => {
    authenticateAs()
    mockProducts(async () => {
      await delay('infinite')
      return HttpResponse.json(page([]))
    })
    renderApp(['/products'])

    expect(await screen.findByLabelText('Cargando productos')).toBeInTheDocument()
  })

  it('muestra el estado vacío cuando no hay coincidencias', async () => {
    authenticateAs()
    mockProducts(() => HttpResponse.json(page([])))
    renderApp(['/products'])

    expect(
      await screen.findByText('No se encontraron productos con esos filtros.'),
    ).toBeInTheDocument()
  })

  it('muestra el error del backend y permite reintentar', async () => {
    const user = userEvent.setup()
    authenticateAs()
    let fail = true
    mockProducts(() =>
      fail
        ? errorResponse('error', 'No se pudo consultar el catálogo.', 500)
        : HttpResponse.json(page([MOUNTAIN])),
    )
    renderApp(['/products'])

    expect(await screen.findByText('No se pudo consultar el catálogo.')).toBeInTheDocument()
    fail = false
    await user.click(screen.getByRole('button', { name: 'Reintentar' }))
    expect(await screen.findByRole('link', { name: 'Mountain-100 Black, 42' })).toBeInTheDocument()
  })

  it('envía la búsqueda al backend y vuelve a la primera página', async () => {
    const user = userEvent.setup()
    authenticateAs()
    const calls = mockProducts(() => HttpResponse.json(page([MOUNTAIN], 45)))
    renderApp(['/products?page=2'])

    await screen.findByRole('table', { name: 'Productos' })
    expect(calls.at(-1)?.get('page')).toBe('2')

    await user.type(screen.getByLabelText('Buscar'), 'mountain')

    await waitFor(() => expect(calls.at(-1)?.get('search')).toBe('mountain'))
    expect(calls.at(-1)?.get('page')).toBe('1')
    // El debounce evita una petición por cada letra.
    expect(calls.filter((params) => params.has('search')).length).toBeLessThan(3)
  })

  it('filtra por categoría y limita las subcategorías a esa categoría', async () => {
    const user = userEvent.setup()
    authenticateAs()
    const calls = mockProducts(() => HttpResponse.json(page([MOUNTAIN])))
    renderApp(['/products'])

    await screen.findByRole('table', { name: 'Productos' })
    await user.click(screen.getByRole('combobox', { name: 'Categoría' }))
    await user.click(await screen.findByRole('option', { name: 'Bikes' }))
    await waitFor(() => expect(calls.at(-1)?.get('category_id')).toBe('1'))

    await user.click(screen.getByRole('combobox', { name: 'Subcategoría' }))
    const options = await screen.findAllByRole('option')
    expect(options.map((option) => option.textContent)).toEqual([
      'Todas',
      'Mountain Bikes',
      'Road Bikes',
    ])
    await user.click(screen.getByRole('option', { name: 'Road Bikes' }))
    await waitFor(() => expect(calls.at(-1)?.get('subcategory_id')).toBe('2'))
    expect(calls.at(-1)?.get('category_id')).toBe('1')
  })

  it('pagina en el servidor', async () => {
    const user = userEvent.setup()
    authenticateAs()
    const calls = mockProducts(() => HttpResponse.json(page([MOUNTAIN], 45)))
    renderApp(['/products'])

    expect(await screen.findByText('1–20 de 45')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Página siguiente' }))

    await waitFor(() => expect(calls.at(-1)?.get('page')).toBe('2'))
    expect(calls.at(-1)?.get('page_size')).toBe('20')
    expect(await screen.findByText('21–40 de 45')).toBeInTheDocument()
  })
})
