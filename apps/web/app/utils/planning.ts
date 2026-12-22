import type { Schemas } from '@cropstar/api-client'
import type { GridColumn } from './planning-grid'
import type { ChartPlot } from './planning-charts'
import { landUseLabel } from './land-use'

/** A provisional year's Plot whose Land Use is not planned yet (no AMA code). */
export const UNPLANNED_CODE = 'unplanned'

export type PlanningMode = 'rotation' | 'operations' | 'fertilisation'

export const PLANNING_MODES: PlanningMode[] = ['rotation', 'operations', 'fertilisation']

export interface PlanningRow {
  id: string
  plot: Schemas['PlotProperties']
}

/** Plots in Field and Plot number order, as every report lists them. */
export function planningRows(plots: Schemas['PlotProperties'][]): PlanningRow[] {
  return [...plots]
    .sort((a, b) => a.field.number - b.field.number || a.number - b.number)
    .map(plot => ({ id: plot.id, plot }))
}

/** The shown Plots as the charts count them. */
export function chartPlots(rows: PlanningRow[]): ChartPlot[] {
  return rows.map(({ plot }) => ({
    id: plot.id,
    number: `${plot.field.number}.${plot.number}`,
    area: plot.declared_area_ha,
    crop: plot.land_use_name,
    category: plot.land_use_category
  }))
}

/** The three columns every mode starts from, as in the Field Balance: Field.Plot, Land Use, area. */
export function baseColumns(
  titles: { plot: string, crop: string, area: string },
  formatArea: (value: number) => string,
  plotCell?: GridColumn<PlanningRow>['cell'],
  cropCell?: GridColumn<PlanningRow>['cell']
): GridColumn<PlanningRow>[] {
  return [
    { key: 'plot', title: titles.plot, width: 92, pinned: true, readonly: true, cell: plotCell, value: row => `${row.plot.field.number}.${row.plot.number}` },
    { key: 'crop', title: titles.crop, width: 140, pinned: true, readonly: true, cell: cropCell, value: row => landUseLabel(row.plot.land_use_name) },
    { key: 'area', title: titles.area, width: 52, pinned: true, readonly: true, align: 'right', value: row => formatArea(row.plot.declared_area_ha) }
  ]
}
