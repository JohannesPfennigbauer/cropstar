/**
 * The Planning page's charts: what each of their values sums, and from which Plots. Pure: the
 * figures follow the filtered Plots passed in; labels and colours are the chart's.
 */
import { addDaysIso } from './dates'
import type { LandUseCategory } from './land-use'

/**
 * Crop names short enough for a chart axis; the tooltip keeps the full name. Winter and summer
 * forms keep their season as one letter, long names are cut.
 */
export function shortCrop(name: string): string {
  const short = name
    .replace(/weich(?=weizen)/i, '')
    .replace(/^(winter|sommer)-?\s*(.)/i, (_, season: string, first: string) => `${season[0]!.toUpperCase()}.${first.toUpperCase()}`)
  return short.length > 10 ? `${short.slice(0, 8).trimEnd()}.` : short
}

export interface ChartPlot {
  id: string
  /** Field and Plot number, e.g. "7.2". */
  number: string
  area: number
  crop: string
  category: LandUseCategory
}

/** A sum of hectares with the Plots it comes from. */
export interface Share {
  ha: number
  plots: string[]
}

const share = (): Share => ({ ha: 0, plots: [] })

function add(sum: Share, plot: ChartPlot) {
  sum.ha += plot.area
  if (!sum.plots.includes(plot.number)) sum.plots.push(plot.number)
}

export interface CropShare extends Share {
  crop: string
  category: LandUseCategory
}

/** Area per Land Use, largest first. */
export function areaByCrop(plots: ChartPlot[]): CropShare[] {
  const found = new Map<string, CropShare>()
  for (const plot of plots) {
    const entry = found.get(plot.crop) ?? { crop: plot.crop, category: plot.category, ...share() }
    add(entry, plot)
    found.set(plot.crop, entry)
  }
  return [...found.values()].sort((a, b) => b.ha - a.ha)
}

export interface ChartOperation {
  plot_id: string
  operation_type: string
  /** Monday of the planned or performed week. */
  week: string | null
}

/** Hectares worked per calendar week, every week from the first to the last, by Operation Type. */
export function hectaresByWeek(operations: ChartOperation[], plots: ChartPlot[]): { weeks: string[], types: string[], values: Record<string, Share[]> } {
  const byId = new Map(plots.map(p => [p.id, p]))
  const dated = operations.filter(o => o.week !== null && byId.has(o.plot_id))
  if (!dated.length) return { weeks: [], types: [], values: {} }
  const sorted = dated.map(o => o.week!).sort()
  const weeks: string[] = []
  for (let week = sorted[0]!; week <= sorted.at(-1)!; week = addDaysIso(week, 7)) weeks.push(week)
  const types = [...new Set(dated.map(o => o.operation_type))].sort()
  const values = Object.fromEntries(types.map(type => [type, weeks.map(share)]))
  for (const o of dated) add(values[o.operation_type]![weeks.indexOf(o.week!)]!, byId.get(o.plot_id)!)
  return { weeks, types, values }
}

export interface TypeCount extends Share {
  type: string
  count: number
}

/** How many Operations of each type the season holds, and on how many hectares. */
export function operationsByType(operations: ChartOperation[], plots: ChartPlot[]): TypeCount[] {
  const byId = new Map(plots.map(p => [p.id, p]))
  const found = new Map<string, TypeCount>()
  for (const o of operations) {
    const plot = byId.get(o.plot_id)
    if (!plot) continue
    const entry = found.get(o.operation_type) ?? { type: o.operation_type, count: 0, ...share() }
    entry.count++
    add(entry, plot)
    found.set(o.operation_type, entry)
  }
  return [...found.values()].sort((a, b) => b.count - a.count || a.type.localeCompare(b.type))
}

export interface PlannedCrop { crop: string, category: LandUseCategory }

/** Area per Land Use in each year; `null` crop is not planned yet. */
export function areaByYear(plots: ChartPlot[], years: number[], planned: (plotId: string, year: number) => PlannedCrop | null): { crops: (PlannedCrop | null)[], values: Share[][] } {
  const crops: (PlannedCrop | null)[] = []
  const values: Share[][] = []
  for (const [index, year] of years.entries()) {
    for (const plot of plots) {
      const crop = planned(plot.id, year)
      let i = crops.findIndex(c => (c?.crop ?? null) === (crop?.crop ?? null))
      if (i < 0) {
        i = crops.push(crop) - 1
        values.push(years.map(share))
      }
      add(values[i]![index]!, plot)
    }
  }
  return { crops, values }
}

export interface CropBalance {
  crop: string
  /** Area-weighted kg N/ha over the Plots that can be assessed. */
  recorded: number | null
  planned: number | null
  plots: string[]
  notAssessed: string[]
}

/** The N balance per Land Use, as recorded and with the planned applications. */
export function balanceByCrop(plots: ChartPlot[], balances: Map<string, { recorded: number | null, planned: number | null }>): CropBalance[] {
  return areaByCrop(plots).map(({ crop }) => {
    const own = plots.filter(p => p.crop === crop)
    const assessed = own.filter((p) => {
      const b = balances.get(p.id)
      return b && b.recorded !== null && b.planned !== null
    })
    const area = assessed.reduce((sum, p) => sum + p.area, 0)
    const mean = (key: 'recorded' | 'planned') => area
      ? assessed.reduce((sum, p) => sum + balances.get(p.id)![key]! * p.area, 0) / area
      : null
    return {
      crop,
      recorded: mean('recorded'),
      planned: mean('planned'),
      plots: assessed.map(p => p.number),
      notAssessed: own.filter(p => !assessed.includes(p)).map(p => p.number)
    }
  })
}
