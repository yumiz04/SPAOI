import Chip from '@mui/material/Chip'
import type { RiskLevel } from './api'
import { RISK_LEVELS } from './levels'

/** Nivel de riesgo con icono y texto: no depende solo del color. */
export function RiskLevelChip({ level }: { level: RiskLevel }) {
  const { label, icon, color } = RISK_LEVELS[level]
  return (
    <Chip
      icon={icon}
      label={label}
      color={color}
      size="small"
      variant={level === 'alto' ? 'filled' : 'outlined'}
    />
  )
}
