import CheckCircleOutlineIcon from '@mui/icons-material/CheckCircleOutlined'
import ErrorOutlineIcon from '@mui/icons-material/ErrorOutlined'
import WarningAmberIcon from '@mui/icons-material/WarningAmber'
import type { ReactElement } from 'react'
import type { RiskLevel } from './api'

/** Presentación de los niveles de la §8.3: texto, rango, icono y color. */
export const RISK_LEVELS: Record<
  RiskLevel,
  { label: string; range: string; icon: ReactElement; color: 'error' | 'warning' | 'success' }
> = {
  alto: { label: 'Riesgo alto', range: '70–100', icon: <ErrorOutlineIcon />, color: 'error' },
  medio: { label: 'Riesgo medio', range: '35–69', icon: <WarningAmberIcon />, color: 'warning' },
  bajo: {
    label: 'Riesgo bajo',
    range: '0–34',
    icon: <CheckCircleOutlineIcon />,
    color: 'success',
  },
}
