const LOCALE = 'es-MX'

const integerFormat = new Intl.NumberFormat(LOCALE)
// AdventureWorks expresa los precios en dólares estadounidenses.
const moneyFormat = new Intl.NumberFormat(LOCALE, { style: 'currency', currency: 'USD' })
const dateFormat = new Intl.DateTimeFormat(LOCALE, { dateStyle: 'medium', timeZone: 'UTC' })

export function formatInteger(value: number): string {
  return integerFormat.format(value)
}

/** La API envía el dinero como cadena decimal; sólo se convierte para mostrarlo. */
export function formatMoney(value: string | null): string {
  if (value === null || value === '') {
    return '—'
  }
  const amount = Number(value)
  return Number.isFinite(amount) ? moneyFormat.format(amount) : value
}

/**
 * Decimal sin símbolo de moneda: para importes cuya moneda no es única
 * (ventas de AdventureWorks) o no viene en el contrato.
 */
export function formatDecimal(value: string | null, digits = 2): string {
  if (value === null || value === '') {
    return '—'
  }
  const amount = Number(value)
  return Number.isFinite(amount)
    ? amount.toLocaleString(LOCALE, {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      })
    : value
}

const monthFormat = new Intl.DateTimeFormat(LOCALE, {
  month: 'short',
  year: 'numeric',
  timeZone: 'UTC',
})

/** `2014-06` → «jun 2014». */
export function formatMonth(month: string): string {
  const date = new Date(`${month}-01T00:00:00Z`)
  return Number.isNaN(date.getTime()) ? month : monthFormat.format(date)
}

export function formatDate(value: string | null): string {
  if (!value) {
    return '—'
  }
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : dateFormat.format(date)
}

/** Lee un entero positivo de la URL; cualquier otro valor se ignora. */
export function parsePositiveInt(value: string | null): number | null {
  if (!value || !/^\d+$/.test(value)) {
    return null
  }
  const parsed = Number(value)
  return parsed >= 1 ? parsed : null
}
