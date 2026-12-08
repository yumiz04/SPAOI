import Chip from '@mui/material/Chip'
import Tooltip from '@mui/material/Tooltip'

export type DataKind = 'historico' | 'calculo' | 'pronostico'

const KINDS: Record<
  DataKind,
  { label: string; help: string; color: 'default' | 'info' | 'warning' }
> = {
  historico: {
    label: 'Histórico',
    help: 'Dato registrado en AdventureWorks, sin transformar.',
    color: 'default',
  },
  calculo: {
    label: 'Cálculo',
    help: 'Valor calculado por el sistema a partir de datos históricos.',
    color: 'info',
  },
  pronostico: {
    label: 'Pronóstico',
    help: 'Estimación futura; puede no cumplirse.',
    color: 'warning',
  },
}

interface DataKindChipProps {
  kind: DataKind
}

/** Etiqueta que indica si un valor es histórico, un cálculo o un pronóstico (§11.2). */
export function DataKindChip({ kind }: DataKindChipProps) {
  const { label, help, color } = KINDS[kind]
  return (
    <Tooltip title={help}>
      <Chip label={label} size="small" variant="outlined" color={color} />
    </Tooltip>
  )
}
