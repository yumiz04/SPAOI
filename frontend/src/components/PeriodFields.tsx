import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'

interface PeriodFieldsProps {
  from: string
  to: string
  onChange: (period: { from: string; to: string }) => void
  /** Mensaje de validación del periodo; se muestra bajo la fecha final. */
  error?: string | null
  /** Rango del histórico disponible, como ayuda bajo la fecha inicial. */
  hint?: string
}

/** Fechas inicial y final inclusivas (`YYYY-MM-DD`). */
export function PeriodFields({ from, to, onChange, error, hint }: PeriodFieldsProps) {
  return (
    <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
      <TextField
        type="date"
        label="Desde"
        value={from}
        onChange={(event) => onChange({ from: event.target.value, to })}
        size="small"
        helperText={hint}
        slotProps={{ inputLabel: { shrink: true } }}
      />
      <TextField
        type="date"
        label="Hasta"
        value={to}
        onChange={(event) => onChange({ from, to: event.target.value })}
        size="small"
        error={Boolean(error)}
        helperText={error ?? undefined}
        slotProps={{ inputLabel: { shrink: true } }}
      />
    </Stack>
  )
}
