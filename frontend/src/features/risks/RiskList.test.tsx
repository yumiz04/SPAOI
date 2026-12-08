import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { authenticateAs } from '../../test/auth'
import { LOCATIONS, page } from '../../test/fixtures'
import { api, errorResponse } from '../../test/handlers'
import { renderApp } from '../../test/renderApp'
import { server } from '../../test/server'
import type { RiskEvaluation } from './api'

const HIGH: RiskEvaluation = {
  id: 11,
  product: { id: 876, product_number: 'RA-H123', name: 'Hitch Rack - 4-Bike' },
  location: { id: 7, name: 'Finished Goods Storage' },
  score: '90.00',
  level: 'alto',
  evaluated_at: '2026-12-08T10:00:00Z',
  reference_date: '2014-06-30',
  explanation: 'Riesgo alto (90.00/100): cobertura de 0.0 días (baja).',
  variables: {
    stock: 0,
    daily_demand: 3.9524,
    weekly_sales: [8, 14, 5, 258, 11, 7, 5, 4, 3, 5, 4, 8],
    coverage_days: 0,
    lead_time_days: 45,
    lead_time_source: 'proveedores',
    vendors: 1,
    coefficient_of_variation: 2.5126,
  },
  memberships: {
    cobertura: { baja: 1, media: 0, alta: 0 },
    tiempo_entrega: { corto: 0, medio: 0, largo: 1 },
    variabilidad: { baja: 0, media: 0, alta: 1 },
  },
  activated_rules: [
    {
      rule: 'Si la cobertura es baja, el tiempo de entrega es largo y la variabilidad es alta, el riesgo es muy alto',
      risk_term: 'muy_alto',
      activation: 1,
      from_specification: true,
    },
  ],
  missing_data: [],
  notes: ['Coeficiente de variación mayor que 3: se evalúa como el máximo.'],
}

const MEDIUM: RiskEvaluation = {
  ...HIGH,
  id: 12,
  product: { id: 870, product_number: 'WB-H098', name: 'Water Bottle - 30 oz.' },
  score: '50.00',
  level: 'medio',
  variables: { ...HIGH.variables!, stock: 252, coverage_days: 3528, lead_time_source: 'fabricacion' },
  memberships: {
    cobertura: { baja: 0, media: 0.4, alta: 0.6 },
    tiempo_entrega: { corto: 0, medio: 0, largo: 1 },
    variabilidad: { baja: 0, media: 0, alta: 1 },
  },
  activated_rules: [
    {
      rule: 'Si la cobertura es alta, el tiempo de entrega es largo y la variabilidad es alta, el riesgo es medio',
      risk_term: 'medio',
      activation: 0.6,
      from_specification: true,
    },
    {
      rule: 'Si la cobertura es media, el tiempo de entrega es largo y la variabilidad es alta, el riesgo es alto',
      risk_term: 'alto',
      activation: 0.4,
      from_specification: false,
    },
  ],
  missing_data: ['Sin proveedores ni días de fabricación: tiempo de entrega desconocido.'],
}

const LOW: RiskEvaluation = {
  ...HIGH,
  id: 13,
  product: null,
  score: '10.00',
  level: 'bajo',
  variables: null,
  activated_rules: [],
}

function mockRisks(respond: () => Response = () => HttpResponse.json(page([HIGH, MEDIUM, LOW]))) {
  const calls: URLSearchParams[] = []
  server.use(
    http.get(api('/api/locations/'), () => HttpResponse.json(page(LOCATIONS))),
    http.get(api('/api/products/'), () => HttpResponse.json(page([]))),
    http.get(api('/api/risks/'), ({ request }) => {
      calls.push(new URL(request.url).searchParams)
      return respond()
    }),
  )
  return calls
}

describe('página Riesgos', () => {
  it('muestra cada evaluación con su etiqueta de nivel', async () => {
    authenticateAs()
    mockRisks()
    renderApp(['/risks'])

    const table = await screen.findByRole('table', { name: 'Evaluaciones de riesgo' })
    const rows = within(table).getAllByRole('row').slice(1)
    expect(rows.map((row) => row.getAttribute('data-level'))).toEqual(['alto', 'medio', 'bajo'])
    expect(within(rows[0]).getByText('Riesgo alto')).toBeInTheDocument()
    expect(within(rows[0]).getByTestId('ErrorOutlinedIcon')).toBeInTheDocument()
    expect(within(rows[0]).getByText('0.0 días')).toBeInTheDocument()
    expect(within(rows[1]).getByText('Riesgo medio')).toBeInTheDocument()
    expect(within(rows[2]).getByText('Riesgo bajo')).toBeInTheDocument()
    expect(within(rows[2]).getByText('No disponible en el catálogo')).toBeInTheDocument()
    expect(screen.getByText('Cálculo')).toBeInTheDocument()
  })

  it('filtra por nivel y ubicación', async () => {
    authenticateAs()
    const calls = mockRisks()
    const user = userEvent.setup()
    renderApp(['/risks'])

    await screen.findByRole('table', { name: 'Evaluaciones de riesgo' })
    await user.click(screen.getByRole('combobox', { name: 'Nivel' }))
    await user.click(await screen.findByRole('option', { name: 'Riesgo alto (70–100)' }))
    await waitFor(() => expect(calls.at(-1)?.get('level')).toBe('alto'))

    await user.click(screen.getByRole('combobox', { name: 'Ubicación' }))
    await user.click(await screen.findByRole('option', { name: LOCATIONS[0].name }))
    await waitFor(() => expect(calls.at(-1)?.get('location_id')).toBe(String(LOCATIONS[0].id)))
    expect(calls.at(-1)?.get('level')).toBe('alto')
  })

  it('abre la explicación con variables, pertenencias, reglas y datos faltantes', async () => {
    authenticateAs()
    mockRisks()
    const user = userEvent.setup()
    renderApp(['/risks'])

    await user.click(
      await screen.findByRole('button', {
        name: 'Ver explicación de Water Bottle - 30 oz. en Finished Goods Storage',
      }),
    )

    const panel = await screen.findByRole('presentation')
    expect(within(panel).getByText('Explicación del riesgo')).toBeInTheDocument()
    expect(within(panel).getByText('Datos faltantes')).toBeInTheDocument()
    expect(within(panel).getByText(MEDIUM.missing_data[0])).toBeInTheDocument()
    const variables = within(panel).getByRole('table', { name: 'Variables del riesgo' })
    expect(within(variables).getByText('3,528.0 días')).toBeInTheDocument()
    expect(within(variables).getByText('media 0.40')).toBeInTheDocument()
    expect(within(variables).getByText('alta 0.60')).toBeInTheDocument()
    expect(within(variables).getByText('Días de fabricación del producto (sin proveedor).')).toBeInTheDocument()
    const rules = within(panel).getByRole('table', { name: 'Reglas activadas' })
    expect(within(rules).getAllByRole('row')).toHaveLength(3)
    expect(within(rules).getByText('60.0 %')).toBeInTheDocument()
    expect(within(rules).getAllByText('Regla §8.4')).toHaveLength(1)
    expect(within(panel).getByText(MEDIUM.notes[0])).toBeInTheDocument()

    await user.click(within(panel).getByRole('button', { name: 'Cerrar explicación' }))
    await waitFor(() => expect(screen.queryByText('Explicación del riesgo')).not.toBeInTheDocument())
  })

  it('el analista no puede ejecutar la evaluación', async () => {
    authenticateAs()
    mockRisks(() => HttpResponse.json(page([])))
    renderApp(['/risks'])

    expect(
      await screen.findByText(
        'Todavía no hay evaluaciones de riesgo. Un administrador o encargado debe ejecutarlas.',
      ),
    ).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Evaluar riesgo ahora' })).not.toBeInTheDocument()
  })

  it('el encargado evalúa el riesgo y la tabla se actualiza', async () => {
    authenticateAs({ roles: ['encargado'] })
    let evaluated = false
    mockRisks(() => HttpResponse.json(page(evaluated ? [HIGH] : [])))
    const bodies: unknown[] = []
    server.use(
      http.post(api('/api/risks/evaluate/'), async ({ request }) => {
        bodies.push(await request.json())
        evaluated = true
        return HttpResponse.json(
          {
            reference_date: '2014-06-30',
            persisted: true,
            evaluated: 281,
            not_evaluated: 788,
            by_level: { alto: 12, medio: 96, bajo: 173 },
          },
          { status: 201 },
        )
      }),
    )
    const user = userEvent.setup()
    renderApp(['/risks'])

    await screen.findByText(/Usa «Evaluar riesgo ahora» para calcularlas/)
    await user.click(screen.getByRole('button', { name: 'Evaluar riesgo ahora' }))

    expect(await screen.findByText(/Se evaluaron 281 productos y ubicaciones/)).toBeInTheDocument()
    expect(bodies).toEqual([{ persist: true, limit: 1 }])
    expect(await screen.findByRole('table', { name: 'Evaluaciones de riesgo' })).toBeInTheDocument()
  })

  it('muestra el error de la API sin trazas', async () => {
    authenticateAs()
    mockRisks(() => errorResponse('server_error', 'Error interno del servidor.', 500))
    renderApp(['/risks'])

    expect(await screen.findByText('Error interno del servidor.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Reintentar' })).toBeInTheDocument()
  })
})
