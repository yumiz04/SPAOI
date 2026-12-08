/** Geometría compartida de las gráficas de columnas en SVG. */

const RADIUS = 4

/** Máximo «redondo» del eje (1, 2, 2.5 o 5 × 10^n) y sus divisiones. */
export function niceScale(max: number): { top: number; ticks: number[] } {
  if (max <= 0) {
    return { top: 1, ticks: [0, 1] }
  }
  const magnitude = 10 ** Math.floor(Math.log10(max))
  const step =
    [0.2, 0.25, 0.5, 1, 2].map((f) => f * magnitude).find((s) => max / s <= 5) ?? magnitude
  const top = Math.ceil(max / step) * step
  const ticks: number[] = []
  for (let value = 0; value <= top + step / 2; value += step) {
    ticks.push(Math.round(value))
  }
  return { top, ticks }
}

/** Columna con las esquinas superiores redondeadas, apoyada en la línea base. */
export function columnPath(x: number, y: number, width: number, height: number): string {
  const r = Math.min(RADIUS, width / 2, height)
  const base = y + height
  return [
    `M${x},${base}`,
    `V${y + r}`,
    `Q${x},${y} ${x + r},${y}`,
    `H${x + width - r}`,
    `Q${x + width},${y} ${x + width},${y + r}`,
    `V${base}`,
    'Z',
  ].join(' ')
}
