import SaveIcon from '@mui/icons-material/Save'
import Alert from '@mui/material/Alert'
import Button from '@mui/material/Button'
import Chip from '@mui/material/Chip'
import Paper from '@mui/material/Paper'
import Stack from '@mui/material/Stack'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { type FormEvent, useState } from 'react'
import { ErrorState, LoadingState } from '../../components/QueryStates'
import { ApiError } from '../../services/apiClient'
import { formatDate, formatDecimal } from '../../services/format'
import {
  type RiskThresholdsInfo,
  type ThresholdsUpdate,
  getThresholds,
  riskKeys,
  updateThresholds,
} from './api'

type Field = keyof ThresholdsUpdate
type FieldErrors = Partial<Record<Field, string>>

const FIELDS: { key: Field; label: string; unit: string; help: string }[] = [
  {
    key: 'coverage_critical_days',
    label: 'Cobertura crítica',
    unit: 'días',
    help: 'Con menos días de cobertura, la cobertura es totalmente «baja».',
  },
  {
    key: 'coverage_low_days',
    label: 'Cobertura baja',
    unit: 'días',
    help: 'Límite de la cobertura «baja»; a partir del doble se considera «alta».',
  },
  {
    key: 'high_variability',
    label: 'Variabilidad alta',
    unit: 'CV',
    help: 'Coeficiente de variación desde el que la variabilidad es totalmente «alta».',
  },
]

function initialValues(info: RiskThresholdsInfo): ThresholdsUpdate {
  return {
    coverage_critical_days: String(info.thresholds.coverage_critical_days),
    coverage_low_days: String(info.thresholds.coverage_low_days),
    high_variability: String(info.thresholds.high_variability),
  }
}

/** Mismas reglas que valida la API; la API sigue siendo la autoridad. */
function validate(values: ThresholdsUpdate, info: RiskThresholdsInfo): FieldErrors {
  const errors: FieldErrors = {}
  const critical = Number(values.coverage_critical_days)
  const low = Number(values.coverage_low_days)
  const variability = Number(values.high_variability)
  const { coverage_max_days: coverageMax, variability_max: variabilityMax } = info.limits
  for (const { key } of FIELDS) {
    if (values[key].trim() === '' || !Number.isFinite(Number(values[key]))) {
      errors[key] = 'Escribe un número.'
    }
  }
  if (!errors.coverage_critical_days && critical <= 0) {
    errors.coverage_critical_days = 'Debe ser mayor que 0.'
  }
  if (!errors.coverage_low_days && low >= coverageMax) {
    errors.coverage_low_days = `Debe ser menor que ${coverageMax} días.`
  } else if (!errors.coverage_low_days && !errors.coverage_critical_days && low <= critical) {
    errors.coverage_low_days = 'Debe ser mayor que la cobertura crítica.'
  }
  if (!errors.high_variability && (variability <= 0 || variability > variabilityMax)) {
    errors.high_variability = `Debe estar entre 0 y ${variabilityMax}.`
  }
  return errors
}

function apiFieldErrors(error: unknown): FieldErrors {
  if (!(error instanceof ApiError)) {
    return {}
  }
  const details = error.details as Record<string, unknown> | null | undefined
  const errors: FieldErrors = {}
  for (const { key } of FIELDS) {
    const value = details?.[key]
    if (Array.isArray(value) && typeof value[0] === 'string') {
      errors[key] = value[0]
    }
  }
  return errors
}

function ThresholdsForm({ info }: { info: RiskThresholdsInfo }) {
  const queryClient = useQueryClient()
  const [values, setValues] = useState<ThresholdsUpdate>(() => initialValues(info))
  const [errors, setErrors] = useState<FieldErrors>({})
  const save = useMutation({
    mutationFn: updateThresholds,
    onSuccess: (data) => {
      queryClient.setQueryData(riskKeys.thresholds, data)
      setValues(initialValues(data))
    },
    onError: (error) => setErrors(apiFieldErrors(error)),
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    const found = validate(values, info)
    setErrors(found)
    if (Object.keys(found).length === 0) {
      save.mutate(values)
    }
  }

  function restoreDefaults() {
    setErrors({})
    setValues({
      coverage_critical_days: String(info.defaults.coverage_critical_days),
      coverage_low_days: String(info.defaults.coverage_low_days),
      high_variability: String(info.defaults.high_variability),
    })
  }

  return (
    <Paper component="form" noValidate onSubmit={submit} sx={{ p: 2 }}>
      <Stack spacing={2}>
        <Typography variant="h6" component="h2">
          Umbrales del motor difuso
        </Typography>
        <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
          {FIELDS.map((field) => (
            <TextField
              key={field.key}
              label={`${field.label} (${field.unit})`}
              type="number"
              value={values[field.key]}
              onChange={(event) => {
                setValues((current) => ({ ...current, [field.key]: event.target.value }))
                save.reset()
              }}
              error={Boolean(errors[field.key])}
              helperText={errors[field.key] ?? field.help}
              slotProps={{ htmlInput: { step: '0.01', min: 0 } }}
              sx={{ flex: 1 }}
            />
          ))}
        </Stack>
        {save.isSuccess ? (
          <Alert severity="success">
            Umbrales guardados. Se aplican en la próxima evaluación de riesgo; las evaluaciones
            guardadas no cambian.
          </Alert>
        ) : null}
        {save.isError && Object.keys(errors).length === 0 ? (
          <Alert severity="error">
            {save.error instanceof ApiError
              ? save.error.message
              : 'No se pudieron guardar los umbrales. Intenta de nuevo.'}
          </Alert>
        ) : null}
        <Stack direction="row" spacing={1} sx={{ justifyContent: 'flex-end' }}>
          <Button onClick={restoreDefaults} disabled={save.isPending}>
            Usar valores predeterminados
          </Button>
          <Button type="submit" variant="contained" startIcon={<SaveIcon />} disabled={save.isPending}>
            {save.isPending ? 'Guardando…' : 'Guardar umbrales'}
          </Button>
        </Stack>
      </Stack>
    </Paper>
  )
}

/** Administración de los umbrales del riesgo de desabasto (solo administrador). */
export function RiskThresholdsAdmin() {
  const thresholds = useQuery({ queryKey: riskKeys.thresholds, queryFn: getThresholds })

  if (thresholds.isPending) {
    return <LoadingState label="Cargando parámetros de riesgo" />
  }
  if (thresholds.isError) {
    return <ErrorState error={thresholds.error} onRetry={() => void thresholds.refetch()} />
  }
  const info = thresholds.data
  return (
    <Stack spacing={2}>
      <Alert severity="info">
        {info.source === 'predeterminado'
          ? 'No hay una configuración guardada: el motor usa los valores predeterminados del prototipo.'
          : `Configuración vigente desde el ${formatDate(info.active?.created_at ?? null)}.`}{' '}
        Los límites son parámetros iniciales y deben calibrarse con escenarios de prueba (§8.3).
        Los niveles de presentación (bajo 0–34, medio 35–69, alto 70–100) no cambian.
      </Alert>

      <ThresholdsForm info={info} />

      <Paper sx={{ p: 2 }}>
        <Typography variant="h6" component="h2" gutterBottom>
          Historial de configuraciones
        </Typography>
        {info.history.length === 0 ? (
          <Typography variant="body2" color="text.secondary">
            Todavía no se ha guardado ninguna configuración.
          </Typography>
        ) : (
          <Table size="small" aria-label="Historial de configuraciones">
            <TableHead>
              <TableRow>
                <TableCell>Fecha</TableCell>
                <TableCell align="right">Cobertura crítica</TableCell>
                <TableCell align="right">Cobertura baja</TableCell>
                <TableCell align="right">Variabilidad alta</TableCell>
                <TableCell>Estado</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {info.history.map((config) => (
                <TableRow key={config.id}>
                  <TableCell>{formatDate(config.created_at)}</TableCell>
                  <TableCell align="right">
                    {formatDecimal(config.coverage_critical_days, 2)} días
                  </TableCell>
                  <TableCell align="right">
                    {formatDecimal(config.coverage_low_days, 2)} días
                  </TableCell>
                  <TableCell align="right">{formatDecimal(config.high_variability, 2)}</TableCell>
                  <TableCell>
                    <Chip
                      size="small"
                      label={config.active ? 'Activa' : 'Anterior'}
                      color={config.active ? 'primary' : 'default'}
                      variant={config.active ? 'filled' : 'outlined'}
                    />
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Paper>
    </Stack>
  )
}
