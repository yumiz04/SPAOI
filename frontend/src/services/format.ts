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
