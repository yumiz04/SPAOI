import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { authenticateAs } from '../../test/auth'
import { DASHBOARD_SUMMARY } from '../../test/fixtures'
import { api, errorResponse } from '../../test/handlers'
import { renderApp } from '../../test/renderApp'
import { server } from '../../test/server'
import type { DashboardSummary } from './api'

function mockSummary(summary: DashboardSummary = DASHBOARD_SUMMARY) {
  server.use(http.get(api('/api/dashboard/summary/'), () => HttpResponse.json(summary)))
}

describe('página Dashboard', () => {
  it('muestra las tarjetas KPI con su tipo de dato', async () => {
    authenticateAs()
    mockSummary()
    renderApp(['/dashboard'])

    const units = await screen.findByRole('region', { name: 'Indicador: Unidades en existencia' })
    expect(within(units).getByText('335,974')).toBeInTheDocument()
    expect(within(units).getByText('Cálculo')).toBeInTheDocument()

    const risk = screen.getByRole('region', { name: 'Indicador: Productos en riesgo alto' })
    expect(within(risk).getByText('No disponible')).toBeInTheDocument()
  })

  it('muestra las alertas de caducidad pendientes por severidad', async () => {
    authenticateAs()
    mockSummary()
    renderApp(['/dashboard'])

    const panel = await screen.findByRole('region', { name: 'Alertas de caducidad' })
    expect(within(panel).getByText('2 pendientes de revisar')).toBeInTheDocument()
    expect(within(panel).getByText('Crítica: 1')).toBeInTheDocument()
    const rows = within(
      within(panel).getByRole('table', { name: 'Alertas de caducidad pendientes' }),
    ).getAllByRole('row')
    expect(rows).toHaveLength(3)
    expect(within(rows[1]).getByText('Water Bottle - 30 oz.')).toBeInTheDocument()
    expect(within(rows[1]).getByText('Crítica')).toBeInTheDocument()
    // Sin nombre hidratado se muestra el identificador.
    expect(within(rows[2]).getByText('Ubicación 60')).toBeInTheDocument()
    expect(within(panel).getByRole('link', { name: 'Ver lotes' })).toHaveAttribute('href', '/lots')
  })

  it('indica que el riesgo no está disponible sin evaluaciones', async () => {
    authenticateAs()
    mockSummary()
    renderApp(['/dashboard'])

    const panel = await screen.findByRole('region', {
      name: 'Productos en riesgo alto',
    })
    expect(
      within(panel).getByText(/Todavía no hay evaluaciones de riesgo de desabasto/),
    ).toBeInTheDocument()
  })

  it('lista los productos en riesgo alto cuando hay evaluaciones', async () => {
    authenticateAs()
    mockSummary({
      ...DASHBOARD_SUMMARY,
      high_risk: {
        kind: 'calculo',
        available: true,
        total: 1,
        results: [
          {
            id: 3,
            product: { id: 776, product_number: 'BK-M82B-42', name: 'Mountain-100 Black, 42' },
            location: { id: 60, name: 'Finished Goods Storage' },
            score: '91.50',
            level: 'alto',
            evaluated_at: '2026-12-07T10:00:00Z',
            explanation: 'Cobertura crítica y demanda variable.',
          },
        ],
      },
    })
    renderApp(['/dashboard'])

    const table = await screen.findByRole('table', { name: 'Productos en riesgo alto' })
    expect(within(table).getByText('Mountain-100 Black, 42')).toBeInTheDocument()
    expect(within(table).getByText('91.5')).toBeInTheDocument()
    expect(within(table).getByText('Cobertura crítica y demanda variable.')).toBeInTheDocument()
  })

  it('muestra las órdenes pendientes como dato histórico', async () => {
    authenticateAs()
    mockSummary()
    renderApp(['/dashboard'])

    const panel = await screen.findByRole('region', { name: 'Órdenes de compra pendientes' })
    expect(within(panel).getByText('Histórico')).toBeInTheDocument()
    expect(within(panel).getByText('237 órdenes pendientes o aprobadas')).toBeInTheDocument()
    expect(within(panel).getByText('Green Lake Bike Company')).toBeInTheDocument()
    expect(within(panel).getByRole('link', { name: 'Ver todas' })).toHaveAttribute(
      'href',
      '/purchases?status=pending',
    )
  })

  it('muestra estados vacíos cuando no hay alertas ni órdenes', async () => {
    authenticateAs()
    mockSummary({
      ...DASHBOARD_SUMMARY,
      expiry_alerts: {
        kind: 'calculo',
        total: 0,
        by_severity: { baja: 0, media: 0, alta: 0, critica: 0 },
        results: [],
      },
      pending_purchase_orders: { kind: 'historico', total: 0, results: [] },
    })
    renderApp(['/dashboard'])

    expect(await screen.findByText('No hay alertas de caducidad pendientes.')).toBeInTheDocument()
    expect(screen.getByText('No hay órdenes de compra pendientes.')).toBeInTheDocument()
  })

  it('muestra el error sin trazas y permite reintentar', async () => {
    const user = userEvent.setup()
    authenticateAs()
    let calls = 0
    server.use(
      http.get(api('/api/dashboard/summary/'), () => {
        calls += 1
        return calls === 1
          ? errorResponse('server_error', 'No fue posible cargar el resumen.', 500)
          : HttpResponse.json(DASHBOARD_SUMMARY)
      }),
    )
    renderApp(['/dashboard'])

    expect(await screen.findByText('No fue posible cargar el resumen.')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Reintentar' }))
    expect(
      await screen.findByRole('region', { name: 'Indicador: Unidades en existencia' }),
    ).toBeInTheDocument()
  })
})
