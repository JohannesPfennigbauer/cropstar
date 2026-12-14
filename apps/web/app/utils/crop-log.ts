import type { Schemas } from '@cropstar/api-client'
import { TELLING_DETAIL } from './operation-details'

type Translate = (key: string) => string
export type LogUnit = Schemas['LogUnit']

/**
 * What a crop production log line says was done: the Operation Type and its telling detail
 * ("Bodenbearbeitung · Scheibenegge"). Never the Farm Input; that has its own column.
 */
export function activityLabel(t: Translate, operationType: string, detail: string | null): string {
  const kind = t(`app.operationTypes.${operationType}`)
  const group = TELLING_DETAIL[operationType]?.group
  return detail && group ? `${kind} · ${t(`app.details.values.${group}.${detail}`)}` : kind
}

// Decimals worth reading per unit: imports carry float noise such as 3,4599083 t/ha.
const DIGITS: Record<LogUnit, number> = {
  t_per_ha: 2,
  kg_per_ha: 1,
  m3_per_ha: 1,
  l_per_ha: 1,
  seeds_per_m2: 1,
  seeds_per_ha: 0
}

/** An amount rounded for reading, e.g. "3,46" t/ha or "75.000" Kö/ha. */
export function logAmount(amount: number, unit: LogUnit, locale: string): string {
  return new Intl.NumberFormat(locale, { maximumFractionDigits: DIGITS[unit] }).format(amount)
}

/** Plots as Field and Plot number: "20.1, 21.1". */
export function plotNumbers(plots: { field_number: number, number: number }[]): string {
  return plots.map(p => `${p.field_number}.${p.number}`).join(', ')
}
