import CloseIcon from '@mui/icons-material/Close'
import PlayArrowIcon from '@mui/icons-material/PlayArrow'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Drawer from '@mui/material/Drawer'
import IconButton from '@mui/material/IconButton'
import LinearProgress from '@mui/material/LinearProgress'
import MenuItem from '@mui/material/MenuItem'
import Paper from '@mui/material/Paper'
import Stack from '@mui/material/Stack'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableContainer from '@mui/material/TableContainer'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { DataKindChip } from '../../components/DataKindChip'
import { PaginationBar } from '../../components/PaginationBar'
import { EmptyState, ErrorState, LoadingState } from '../../components/QueryStates'
import { useUrlFilters } from '../../hooks/useUrlFilters'
import { ApiError } from '../../services/apiClient'
import { formatDate, formatDecimal, formatInteger, parsePositiveInt } from '../../services/format'
import { normalizePageSize } from '../../services/pagination'
import { useAuth } from '../auth/context'
import { ProductPicker } from '../catalog/ProductPicker'
import { LocationSelect } from '../inventory/LocationSelect'
import {
  type RiskEvaluation,
  type RiskFilters,
  type RiskLevel,
  evaluateRisks,
  listRisks,
  riskKeys,
} from './api'
import { RiskExplanation } from './RiskExplanation'
import { RISK_LEVELS } from './levels'
import { RiskLevelChip } from './RiskLevelChip'

const EVALUATOR_ROLES = ['administrador', 'encargado']

function parseLevel(value: string | null): RiskLevel | null {
  return value && value in RISK_LEVELS ? (value as RiskLevel) : null
}

function coverageText(evaluation: RiskEvaluation): string {
  const days = evaluation.variables?.coverage_days
  return days === null || days === undefined ? '—' : `${formatDecimal(String(days), 1)} días`
}

function EvaluateResult({ evaluate }: { evaluate: ReturnType<typeof useEvaluateRisks> }) {
  if (evaluate.isSuccess) {
    const { data } = evaluate
    return (
      <Alert severity="success">
        Se evaluaron {formatInteger(data.evaluated)} productos y ubicaciones con ventas hasta el{' '}
        {formatDate(data.reference_date)}: {data.by_level.alto} alto, {data.by_level.medio} medio
        y {data.by_level.bajo} bajo. {formatInteger(data.not_evaluated)} no se evaluaron por datos
        insuficientes.
      </Alert>
    )
  }
  if (evaluate.isError) {
    return (
      <Alert severity="error">
        {evaluate.error instanceof ApiError
          ? evaluate.error.message
          : 'No se pudo evaluar el riesgo. Intenta de nuevo.'}
      </Alert>
    )
  }
  return null
}

function useEvaluateRisks() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: evaluateRisks,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: riskKeys.all }),
  })
}

/** Última evaluación de riesgo de cada producto y ubicación, con su explicación. */
export function RiskList() {
  const { user } = useAuth()
  const canEvaluate = Boolean(
    user?.is_superuser || user?.roles.some((role) => EVALUATOR_ROLES.includes(role)),
  )
  const { params, update } = useUrlFilters()
  const filters: RiskFilters = {
    level: parseLevel(params.get('level')),
    productId: parsePositiveInt(params.get('product')),
    locationId: parsePositiveInt(params.get('location')),
    page: parsePositiveInt(params.get('page')) ?? 1,
    pageSize: normalizePageSize(parsePositiveInt(params.get('page_size'))),
  }
  const selectedId = parsePositiveInt(params.get('selected'))
  const evaluate = useEvaluateRisks()

  const risks = useQuery({
    queryKey: riskKeys.list(filters),
    queryFn: () => listRisks(filters),
    placeholderData: keepPreviousData,
  })
  const selected = risks.data?.results.find((row) => row.id === selectedId) ?? null
  const hasFilters =
    filters.level !== null || filters.productId !== null || filters.locationId !== null

  function select(id: number | null) {
    update({ selected: id }, { resetPage: false })
  }

  return (
    <Stack spacing={2}>
      <Paper sx={{ p: 2 }}>
        <Stack
          direction={{ xs: 'column', md: 'row' }}
          spacing={2}
          sx={{ justifyContent: 'space-between' }}
        >
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} useFlexGap sx={{ flexWrap: 'wrap' }}>
            <TextField
              select
              label="Nivel"
              value={filters.level ?? ''}
              onChange={(event) => update({ level: event.target.value || null, selected: null })}
              size="small"
              sx={{ minWidth: 180 }}
            >
              <MenuItem value="">Todos los niveles</MenuItem>
              {(Object.keys(RISK_LEVELS) as RiskLevel[]).map((level) => (
                <MenuItem key={level} value={level}>
                  {RISK_LEVELS[level].label} ({RISK_LEVELS[level].range})
                </MenuItem>
              ))}
            </TextField>
            <Box sx={{ minWidth: 280 }}>
              <ProductPicker
                value={filters.productId}
                onChange={(productId) => update({ product: productId, selected: null })}
              />
            </Box>
            <LocationSelect
              value={filters.locationId}
              onChange={(locationId) => update({ location: locationId, selected: null })}
            />
          </Stack>
          {canEvaluate ? (
            <Button
              variant="contained"
              startIcon={<PlayArrowIcon />}
              onClick={() => evaluate.mutate()}
              disabled={evaluate.isPending}
              sx={{ whiteSpace: 'nowrap', flexShrink: 0, alignSelf: 'flex-start' }}
            >
              {evaluate.isPending ? 'Evaluando…' : 'Evaluar riesgo ahora'}
            </Button>
          ) : null}
        </Stack>
        {canEvaluate ? (
          <Box sx={{ mt: evaluate.isIdle || evaluate.isPending ? 0 : 2 }}>
            <EvaluateResult evaluate={evaluate} />
          </Box>
        ) : null}
      </Paper>

      {risks.isPending ? (
        <LoadingState label="Cargando evaluaciones de riesgo" />
      ) : risks.isError ? (
        <ErrorState error={risks.error} onRetry={() => void risks.refetch()} />
      ) : risks.data.count === 0 ? (
        <EmptyState
          message={
            hasFilters
              ? 'No hay evaluaciones de riesgo con esos filtros.'
              : canEvaluate
                ? 'Todavía no hay evaluaciones de riesgo. Usa «Evaluar riesgo ahora» para calcularlas.'
                : 'Todavía no hay evaluaciones de riesgo. Un administrador o encargado debe ejecutarlas.'
          }
        />
      ) : (
        <Paper>
          {risks.isFetching ? <LinearProgress aria-label="Actualizando riesgos" /> : null}
          <Stack direction="row" spacing={1} sx={{ alignItems: 'center', px: 2, pt: 2 }}>
            <DataKindChip kind="calculo" />
            <Typography variant="body2" color="text.secondary">
              Riesgo de desabasto calculado con lógica difusa a partir de la cobertura, el tiempo
              de entrega y la variabilidad de la demanda. Selecciona una fila para ver su
              explicación.
            </Typography>
          </Stack>
          <TableContainer>
            <Table size="small" aria-label="Evaluaciones de riesgo">
              <TableHead>
                <TableRow>
                  <TableCell>Producto</TableCell>
                  <TableCell>Ubicación</TableCell>
                  <TableCell>Nivel</TableCell>
                  <TableCell align="right">Puntaje</TableCell>
                  <TableCell align="right">Cobertura</TableCell>
                  <TableCell>Evaluado</TableCell>
                  <TableCell>Explicación</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {risks.data.results.map((evaluation) => (
                  <TableRow
                    key={evaluation.id}
                    hover
                    selected={evaluation.id === selectedId}
                    data-level={evaluation.level}
                  >
                    <TableCell>{evaluation.product?.name ?? 'No disponible en el catálogo'}</TableCell>
                    <TableCell>{evaluation.location?.name ?? 'No disponible'}</TableCell>
                    <TableCell>
                      <RiskLevelChip level={evaluation.level} />
                    </TableCell>
                    <TableCell align="right">{formatDecimal(evaluation.score, 1)}</TableCell>
                    <TableCell align="right">{coverageText(evaluation)}</TableCell>
                    <TableCell sx={{ whiteSpace: 'nowrap' }}>
                      {formatDate(evaluation.evaluated_at)}
                    </TableCell>
                    <TableCell>
                      <Button
                        size="small"
                        sx={{ whiteSpace: 'nowrap' }}
                        onClick={() => select(evaluation.id)}
                        aria-label={`Ver explicación de ${evaluation.product?.name ?? 'producto'} en ${evaluation.location?.name ?? 'ubicación'}`}
                      >
                        Ver explicación
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
          <PaginationBar
            count={risks.data.count}
            page={filters.page}
            pageSize={filters.pageSize}
            onPageChange={(next) => update({ page: next, selected: null }, { resetPage: false })}
            onPageSizeChange={(next) => update({ page_size: next, selected: null })}
          />
        </Paper>
      )}

      <Drawer
        anchor="right"
        open={selected !== null}
        onClose={() => select(null)}
        slotProps={{ paper: { sx: { width: { xs: '100%', sm: 520 }, p: 3 } } }}
      >
        <Box sx={{ display: 'flex', justifyContent: 'flex-end' }}>
          <IconButton onClick={() => select(null)} aria-label="Cerrar explicación">
            <CloseIcon />
          </IconButton>
        </Box>
        {selected ? <RiskExplanation evaluation={selected} /> : null}
      </Drawer>
    </Stack>
  )
}
