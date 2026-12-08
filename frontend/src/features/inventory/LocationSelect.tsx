import MenuItem from '@mui/material/MenuItem'
import TextField from '@mui/material/TextField'
import { useLocations } from './useLocations'

interface LocationSelectProps {
  value: number | null
  onChange: (locationId: number | null) => void
  /** Texto de la opción «sin filtro». */
  allLabel?: string
  /** Texto bajo el selector cuando falla la carga de ubicaciones. */
  errorText?: string
}

/** Selector de ubicación alimentado por `GET /api/locations/`. */
export function LocationSelect({
  value,
  onChange,
  allLabel = 'Todas las ubicaciones',
  errorText = 'No se pudieron cargar las ubicaciones.',
}: LocationSelectProps) {
  const locations = useLocations()

  return (
    <TextField
      select
      label="Ubicación"
      value={locations.data ? (value ?? '') : ''}
      onChange={(event) => onChange(event.target.value ? Number(event.target.value) : null)}
      size="small"
      sx={{ minWidth: 260 }}
      disabled={!locations.data}
      helperText={
        locations.isError ? errorText : locations.isPending ? 'Cargando ubicaciones…' : undefined
      }
    >
      <MenuItem value="">{allLabel}</MenuItem>
      {(locations.data?.results ?? []).map((location) => (
        <MenuItem key={location.id} value={location.id}>
          {location.name}
        </MenuItem>
      ))}
    </TextField>
  )
}
