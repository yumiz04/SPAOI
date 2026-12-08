import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { authenticateAs } from '../../test/auth'
import { page } from '../../test/fixtures'
import { api } from '../../test/handlers'
import { renderApp } from '../../test/renderApp'
import { server } from '../../test/server'
import type { Forecast } from './api'

const WATER_BOTTLE: Forecast = {
  id: 5,
  kind: 'pronostico',
  product: { id: 870, product_number: 'WB-H098', name: 'Water Bottle - 30 oz.' },
  location_id: null,
  method: 'promedio_movil',
  window: 3,
  horizon_days: 30,
  estimated_demand: '391.98',
  generated_at: '2026-12-08T10:00:00Z',
  cutoff_date: '2014-06-30',
  period: 'mes',
  daily_demand: 13.0659,
  months_used: [
    { month: '2014-04', units: 386, days: 30 },
    { month: '2014-05', units: 642, days: 31 },
    { month: '2014-06', units: 161, days: 30 },
  ],
  history: [
    { month: '2014-03', units: 0 },
    { month: '2014-04', units: 386 },
    { month: '2014-05', units: 642 },
    { month: '2014-06', units: 161 },
  ],
  evaluation: {
    holdout_months: 3,
    start: '2014-04',
    end: '2014-06',
    method: { n: 3, mae: 215.6556, rmse: 261.4227, wape: 0.5441, actual_total: 1189, forecast_total: 1732.03 },
    naive: { n: 3, mae: 436.3656, rmse: 474.0253, wape: 1.101, actual_total: 1189, forecast_total: 2498.1 },
    beats_naive: true,
  },
  notes: [],
}

const TIRE_TUBE: Forecast = {
  ...WATER_BOTTLE,
  id: 6,
  product: { id: 921, product_number: 'TT-M928', name: 'Mountain Tire Tube' },
  method: 'ingenuo',
  window: null,
  estimated_demand: '182.00',
  evaluation: { ...WATER_BOTTLE.evaluation!, beats_naive: false },
  notes: ['Historial corto (2 meses): estimación poco confiable.'],
}

const NO_EVALUATION: Forecast = { ...WATER_BOTTLE, id: 7, evaluation: null }

function mockForecasts(results: Forecast[] = [WATER_BOTTLE, TIRE_TUBE]) {
  const calls: URLSearchParams[] = []
  server.use(
    http.get(api('/api/products/'), () => HttpResponse.json(page([]))),
    http.get(api('/api/forecasts/'), ({ request }) => {
      calls.push(new URL(request.url).searchParams)
      return HttpResponse.json(page(results))
    }),
  )
  return calls
}

describe('página Pronósticos', () => {
  it('marca los valores como pronóstico y grafica el primero', async () => {
    authenticateAs()
    mockForecasts()
    renderApp(['/forecasts'])

    const table = await screen.findByRole('table', { name: 'Pronósticos de demanda' })
    const rows = within(table).getAllByRole('row').slice(1)
    expect(within(rows[0]).getByText('Promedio móvil de 3 meses')).toBeInTheDocument()
    expect(within(rows[0]).getByText('≈392.0')).toBeInTheDocument()
    expect(within(rows[0]).getByText('54.4 % / 110.1 %')).toBeInTheDocument()
    expect(within(rows[1]).getByText('Ingenuo (último mes)')).toBeInTheDocument()
    expect(screen.getByText(/No son ventas reales ni decisiones de compra/)).toBeInTheDocument()

    const chart = screen.getByRole('img', {
      name: 'Ventas mensuales y pronóstico de demanda de Water Bottle - 30 oz.',
    })
    expect(
      within(chart).getByLabelText(
        'Próx. 30 días: 392.0 unidades estimadas (pronóstico, Promedio móvil)',
      ),
    ).toBeInTheDocument()
    expect(within(chart).getByText('Meses usados')).toBeInTheDocument()
    expect(screen.getAllByText('Pronóstico').length).toBeGreaterThan(1)
    expect(screen.getAllByText('Histórico').length).toBeGreaterThan(0)
    const errors = screen.getByRole('table', { name: 'Error del pronóstico' })
    expect(within(errors).getByText('215.66')).toBeInTheDocument()
  })

  it('cambia de gráfica, muestra la tabla y advierte si el ingenuo fue mejor', async () => {
    authenticateAs()
    mockForecasts()
    const user = userEvent.setup()
    renderApp(['/forecasts'])

    await user.click(
      await screen.findByRole('button', {
        name: 'Ver gráfica de Mountain Tire Tube (Ingenuo (último mes))',
      }),
    )

    expect(
      await screen.findByRole('img', {
        name: 'Ventas mensuales y pronóstico de demanda de Mountain Tire Tube',
      }),
    ).toBeInTheDocument()
    expect(
      screen.getByText('En esos meses, el pronóstico ingenuo tuvo menor error que este método.'),
    ).toBeInTheDocument()
    expect(screen.getByText(TIRE_TUBE.notes[0])).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Tabla' }))
    const table = screen.getByRole('table', { name: 'Ventas mensuales y pronóstico' })
    const last = within(table).getAllByRole('row').at(-1)!
    expect(within(last).getByText('Próx. 30 días')).toBeInTheDocument()
    expect(within(last).getByText('Pronóstico')).toBeInTheDocument()
    expect(within(table).getByText(/abr 2014 · usado en el cálculo/)).toBeInTheDocument()
  })

  it('filtra por método', async () => {
    authenticateAs()
    const calls = mockForecasts()
    const user = userEvent.setup()
    renderApp(['/forecasts'])

    await screen.findByRole('table', { name: 'Pronósticos de demanda' })
    await user.click(screen.getByRole('combobox', { name: 'Método' }))
    await user.click(await screen.findByRole('option', { name: 'Ingenuo (último mes)' }))

    await waitFor(() => expect(calls.at(-1)?.get('method')).toBe('ingenuo'))
  })

  it('indica cuando no hay evaluación del error', async () => {
    authenticateAs()
    mockForecasts([NO_EVALUATION])
    renderApp(['/forecasts'])

    expect(
      await screen.findByText(/No hay historial suficiente para reservar meses/),
    ).toBeInTheDocument()
    expect(screen.getByText('Sin evaluación')).toBeInTheDocument()
  })

  it('muestra el estado vacío', async () => {
    authenticateAs()
    mockForecasts([])
    renderApp(['/forecasts'])

    expect(
      await screen.findByText('Todavía no se han generado pronósticos de demanda.'),
    ).toBeInTheDocument()
  })
})
