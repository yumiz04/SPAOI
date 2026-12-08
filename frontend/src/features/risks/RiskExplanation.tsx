import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Chip from '@mui/material/Chip'
import Divider from '@mui/material/Divider'
import LinearProgress from '@mui/material/LinearProgress'
import Stack from '@mui/material/Stack'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import Typography from '@mui/material/Typography'
import { DataKindChip } from '../../components/DataKindChip'
import { formatDate, formatDecimal, formatInteger } from '../../services/format'
import type { RiskEvaluation, RiskVariables } from './api'
import { RiskLevelChip } from './RiskLevelChip'

/** `muy_alto` → «muy alto». */
function termLabel(term: string): string {
  return term.replace(/_/g, ' ')
}

function number(value: number | null, digits: number, unit = ''): string {
  if (value === null) {
    return 'No disponible'
  }
  return `${formatDecimal(String(value), digits)}${unit}`
}

const FUZZY_VARIABLES: {
  key: string
  label: string
  value: (variables: RiskVariables) => string
  help: (variables: RiskVariables) => string
}[] = [
  {
    key: 'cobertura',
    label: 'Cobertura',
    value: (v) => number(v.coverage_days, 1, ' días'),
    help: (v) =>
      `Existencia de ${formatInteger(v.stock)} unidades / demanda de ${formatDecimal(String(v.daily_demand), 2)} unidades por día.`,
  },
  {
    key: 'tiempo_entrega',
    label: 'Tiempo de entrega',
    value: (v) => number(v.lead_time_days, 1, ' días'),
    help: (v) =>
      v.lead_time_source === 'fabricacion'
        ? 'Días de fabricación del producto (sin proveedor).'
        : `Promedio declarado por ${formatInteger(v.vendors)} ${v.vendors === 1 ? 'proveedor' : 'proveedores'}.`,
  },
  {
    key: 'variabilidad',
    label: 'Variabilidad (CV)',
    value: (v) => number(v.coefficient_of_variation, 2),
    help: () => 'Coeficiente de variación de las ventas semanales.',
  },
]

/** Orden de los términos de cada variable (jsonb no conserva el orden de las claves). */
const TERM_ORDER: Record<string, string[]> = {
  cobertura: ['baja', 'media', 'alta'],
  tiempo_entrega: ['corto', 'medio', 'largo'],
  variabilidad: ['baja', 'media', 'alta'],
}

function Memberships({
  variable,
  degrees,
}: {
  variable: string
  degrees: Record<string, number> | undefined
}) {
  if (!degrees) {
    return <>—</>
  }
  const order = TERM_ORDER[variable] ?? []
  const rank = (term: string) => (order.includes(term) ? order.indexOf(term) : order.length)
  const entries = Object.entries(degrees)
    .filter(([, degree]) => degree > 0)
    .sort(([a], [b]) => rank(a) - rank(b))
  return (
    <Stack direction="row" spacing={0.5} sx={{ flexWrap: 'wrap', rowGap: 0.5 }}>
      {entries.map(([term, degree]) => (
        <Chip
          key={term}
          size="small"
          variant={degree >= 0.5 ? 'filled' : 'outlined'}
          label={`${termLabel(term)} ${formatDecimal(String(degree), 2)}`}
        />
      ))}
    </Stack>
  )
}

interface RiskExplanationProps {
  evaluation: RiskEvaluation
}

/** Explicación de una evaluación: variables, pertenencias, reglas activadas y faltantes (§8.5). */
export function RiskExplanation({ evaluation }: RiskExplanationProps) {
  const variables = evaluation.variables
  return (
    <Stack spacing={2}>
      <Box>
        <Typography variant="overline" color="text.secondary">
          Explicación del riesgo
        </Typography>
        <Typography variant="h6">{evaluation.product?.name ?? 'Producto no disponible'}</Typography>
        <Typography variant="body2" color="text.secondary">
          {evaluation.location?.name ?? 'Ubicación no disponible'}
        </Typography>
      </Box>

      <Stack direction="row" spacing={2} sx={{ alignItems: 'center' }}>
        <Typography variant="h4" component="p" sx={{ fontWeight: 700 }}>
          {formatDecimal(evaluation.score, 1)}
          <Typography component="span" variant="body2" color="text.secondary">
            {' '}
            / 100
          </Typography>
        </Typography>
        <RiskLevelChip level={evaluation.level} />
        <DataKindChip kind="calculo" />
      </Stack>
      <Typography variant="body2">{evaluation.explanation}</Typography>
      <Typography variant="caption" color="text.secondary">
        Evaluado el {formatDate(evaluation.evaluated_at)}
        {evaluation.reference_date
          ? ` con ventas hasta el ${formatDate(evaluation.reference_date)}`
          : ''}
        . Es una alerta de apoyo: valídala antes de comprar.
      </Typography>

      {evaluation.missing_data.length > 0 ? (
        <Alert severity="warning">
          <Typography variant="subtitle2">Datos faltantes</Typography>
          <Box component="ul" sx={{ m: 0, pl: 2.5 }}>
            {evaluation.missing_data.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </Box>
        </Alert>
      ) : null}

      <Divider />
      <Typography variant="subtitle1" component="h3">
        Variables
      </Typography>
      {variables ? (
        <Table size="small" aria-label="Variables del riesgo">
          <TableHead>
            <TableRow>
              <TableCell>Variable</TableCell>
              <TableCell align="right">Valor</TableCell>
              <TableCell>Pertenencia</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {FUZZY_VARIABLES.map((item) => (
              <TableRow key={item.key}>
                <TableCell>
                  <Typography variant="body2">{item.label}</Typography>
                  <Typography variant="caption" color="text.secondary">
                    {item.help(variables)}
                  </Typography>
                </TableCell>
                <TableCell align="right" sx={{ whiteSpace: 'nowrap' }}>
                  {item.value(variables)}
                </TableCell>
                <TableCell>
                  <Memberships variable={item.key} degrees={evaluation.memberships[item.key]} />
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      ) : (
        <Typography variant="body2" color="text.secondary">
          Esta evaluación no guardó el detalle de sus variables.
        </Typography>
      )}

      <Divider />
      <Typography variant="subtitle1" component="h3">
        Reglas activadas
      </Typography>
      {evaluation.activated_rules.length === 0 ? (
        <Typography variant="body2" color="text.secondary">
          No hay reglas registradas para esta evaluación.
        </Typography>
      ) : (
        <Table size="small" aria-label="Reglas activadas">
          <TableHead>
            <TableRow>
              <TableCell>Regla</TableCell>
              <TableCell sx={{ width: 140 }}>Activación</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {evaluation.activated_rules.map((rule) => {
              const percent = Math.round(rule.activation * 1000) / 10
              return (
                <TableRow key={rule.rule}>
                  <TableCell>
                    <Typography variant="body2">{rule.rule}.</Typography>
                    {rule.from_specification ? (
                      <Chip size="small" variant="outlined" label="Regla §8.4" sx={{ mt: 0.5 }} />
                    ) : null}
                  </TableCell>
                  <TableCell>
                    <Typography variant="body2">{formatDecimal(String(percent), 1)} %</Typography>
                    <LinearProgress
                      variant="determinate"
                      value={percent}
                      aria-label={`Activación de la regla: ${percent} %`}
                    />
                  </TableCell>
                </TableRow>
              )
            })}
          </TableBody>
        </Table>
      )}

      {evaluation.notes.length > 0 ? (
        <>
          <Divider />
          <Typography variant="subtitle1" component="h3">
            Notas del cálculo
          </Typography>
          <Box component="ul" sx={{ m: 0, pl: 2.5 }}>
            {evaluation.notes.map((note) => (
              <Typography component="li" variant="body2" key={note}>
                {note}
              </Typography>
            ))}
          </Box>
        </>
      ) : null}
    </Stack>
  )
}
