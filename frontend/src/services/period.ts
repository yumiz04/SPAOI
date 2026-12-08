/** Máximo de días naturales que aceptan los endpoints con periodo (contrato de la API). */
export const MAX_PERIOD_DAYS = 366

const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/

function toUtc(value: string): number | null {
  if (!ISO_DATE.test(value)) {
    return null
  }
  const time = Date.parse(`${value}T00:00:00Z`)
  return Number.isNaN(time) ? null : time
}

/** Días naturales del periodo contando ambos extremos, o `null` si una fecha no es válida. */
export function periodDays(from: string, to: string): number | null {
  const start = toUtc(from)
  const end = toUtc(to)
  if (start === null || end === null) {
    return null
  }
  return Math.round((end - start) / 86_400_000) + 1
}

/** Mismas reglas que el backend; devuelve el mensaje de error o `null` si es válido. */
export function validatePeriod(from: string, to: string): string | null {
  if (!from || !to) {
    return 'Indica la fecha inicial y la final.'
  }
  const days = periodDays(from, to)
  if (days === null) {
    return 'Las fechas no son válidas.'
  }
  if (days < 1) {
    return 'La fecha final no puede ser anterior a la inicial.'
  }
  if (days > MAX_PERIOD_DAYS) {
    return `El periodo máximo es de ${MAX_PERIOD_DAYS} días.`
  }
  return null
}

/** Meses `YYYY-MM` que toca el periodo, en orden. */
export function monthsBetween(from: string, to: string): string[] {
  const months: string[] = []
  let year = Number(from.slice(0, 4))
  let month = Number(from.slice(5, 7))
  const endYear = Number(to.slice(0, 4))
  const endMonth = Number(to.slice(5, 7))
  while (year < endYear || (year === endYear && month <= endMonth)) {
    months.push(`${year}-${String(month).padStart(2, '0')}`)
    month += 1
    if (month > 12) {
      month = 1
      year += 1
    }
  }
  return months
}
