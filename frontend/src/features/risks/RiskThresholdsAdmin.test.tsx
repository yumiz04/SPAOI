import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { authenticateAs } from '../../test/auth'
import { api } from '../../test/handlers'
import { renderApp } from '../../test/renderApp'
import { server } from '../../test/server'
import type { RiskThresholdsInfo } from './api'

const ADMIN = { roles: ['administrador'] }
const URL = '/admin/risk-parameters'

const DEFAULTS: RiskThresholdsInfo = {
  source: 'predeterminado',
  thresholds: { coverage_critical_days: 7, coverage_low_days: 30, high_variability: 1 },
  active: null,
  defaults: { coverage_critical_days: 7, coverage_low_days: 30, high_variability: 1 },
  limits: { coverage_max_days: 180, variability_max: 3 },
  history: [],
}

const SAVED: RiskThresholdsInfo = {
  ...DEFAULTS,
  source: 'configuracion',
  thresholds: { coverage_critical_days: 10, coverage_low_days: 45, high_variability: 1.5 },
  active: {
    id: 3,
    coverage_critical_days: '10.00',
    coverage_low_days: '45.00',
    high_variability: '1.50',
    active: true,
    created_at: '2026-12-08T10:00:00Z',
  },
  history: [
    {
      id: 3,
      coverage_critical_days: '10.00',
      coverage_low_days: '45.00',
      high_variability: '1.50',
      active: true,
      created_at: '2026-12-08T10:00:00Z',
    },
  ],
}

function mockThresholds(respondToPut?: (body: unknown) => Response) {
  const puts: { body: unknown; csrf: string | null }[] = []
  server.use(
    http.get(api('/api/risks/config/'), () => HttpResponse.json(DEFAULTS)),
    http.put(api('/api/risks/config/'), async ({ request }) => {
      const body = await request.json()
      puts.push({ body, csrf: request.headers.get('X-CSRFToken') })
      return respondToPut ? respondToPut(body) : HttpResponse.json(SAVED)
    }),
  )
  return puts
}

async function fill(label: RegExp, value: string) {
  const user = userEvent.setup()
  const input = screen.getByLabelText(label)
  await user.clear(input)
  await user.type(input, value)
}

describe('parámetros de riesgo', () => {
  it('solo el administrador entra a la pantalla', async () => {
    authenticateAs()
    renderApp([URL])

    expect(await screen.findByRole('heading', { name: 'Acceso denegado' })).toBeInTheDocument()
  })

  it('aparece en el panel de administración', async () => {
    authenticateAs(ADMIN)
    renderApp(['/admin'])

    const link = await screen.findByRole('link', { name: /Parámetros de riesgo/ })
    expect(link).toHaveAttribute('href', URL)
  })

  it('muestra los valores vigentes y guarda una nueva configuración', async () => {
    authenticateAs(ADMIN)
    const puts = mockThresholds()
    const user = userEvent.setup()
    renderApp([URL])

    expect(
      await screen.findByText(/el motor usa los valores predeterminados del prototipo/),
    ).toBeInTheDocument()
    expect(screen.getByLabelText(/Cobertura crítica/)).toHaveValue(7)
    expect(screen.getByLabelText(/Cobertura baja/)).toHaveValue(30)
    expect(screen.getByLabelText(/Variabilidad alta/)).toHaveValue(1)

    await fill(/Cobertura crítica/, '10')
    await fill(/Cobertura baja/, '45')
    await fill(/Variabilidad alta/, '1.5')
    await user.click(screen.getByRole('button', { name: 'Guardar umbrales' }))

    expect(await screen.findByText(/Umbrales guardados/)).toBeInTheDocument()
    expect(puts).toEqual([
      {
        body: { coverage_critical_days: '10', coverage_low_days: '45', high_variability: '1.5' },
        csrf: 'csrf-from-endpoint',
      },
    ])
    const history = screen.getByRole('table', { name: 'Historial de configuraciones' })
    expect(within(history).getByText('Activa')).toBeInTheDocument()
    expect(within(history).getByText('45.00 días')).toBeInTheDocument()
  })

  it('valida los umbrales antes de enviarlos', async () => {
    authenticateAs(ADMIN)
    const puts = mockThresholds()
    const user = userEvent.setup()
    renderApp([URL])

    await screen.findByLabelText(/Cobertura baja/)
    await fill(/Cobertura baja/, '5')
    await fill(/Variabilidad alta/, '4')
    await user.click(screen.getByRole('button', { name: 'Guardar umbrales' }))

    expect(screen.getByText('Debe ser mayor que la cobertura crítica.')).toBeInTheDocument()
    expect(screen.getByText('Debe estar entre 0 y 3.')).toBeInTheDocument()
    expect(puts).toEqual([])
  })

  it('muestra los errores de campo que devuelve la API', async () => {
    authenticateAs(ADMIN)
    mockThresholds(() =>
      HttpResponse.json(
        {
          error: {
            code: 'validation_error',
            message: 'Datos inválidos.',
            details: { coverage_low_days: ['Debe ser mayor que la cobertura crítica.'] },
          },
        },
        { status: 400 },
      ),
    )
    const user = userEvent.setup()
    renderApp([URL])

    await screen.findByLabelText(/Cobertura baja/)
    await user.click(screen.getByRole('button', { name: 'Guardar umbrales' }))

    expect(
      await screen.findByText('Debe ser mayor que la cobertura crítica.'),
    ).toBeInTheDocument()
    expect(screen.queryByText(/Umbrales guardados/)).not.toBeInTheDocument()
  })
})
