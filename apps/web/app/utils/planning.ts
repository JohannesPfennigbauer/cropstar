import type { Schemas } from '@cropstar/api-client'
import type { GridColumn } from './planning-grid'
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

/** The three columns every mode starts from, as in the Field Balance: Field.Plot, Land Use, area. */
export function baseColumns(
  titles: { plot: string, crop: string, area: string },
  formatArea: (value: number) => string,
  plotCell?: GridColumn<PlanningRow>['cell'],
  cropCell?: GridColumn<PlanningRow>['cell']
): GridColumn<PlanningRow>[] {
  return [
    { key: 'plot', title: titles.plot, width: 120, pinned: true, readonly: true, cell: plotCell, value: row => `${row.plot.field.number}.${row.plot.number}` },
    { key: 'crop', title: titles.crop, width: 170, pinned: true, readonly: true, cell: cropCell, value: row => landUseLabel(row.plot.land_use_name) },
    { key: 'area', title: titles.area, width: 70, pinned: true, readonly: true, align: 'right', value: row => formatArea(row.plot.declared_area_ha) }
  ]
}
