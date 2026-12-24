import { describe, expect, it } from 'vitest'
import type { ChartPlot } from '../app/utils/planning-charts'
import { areaByYear, balanceByCrop, hectaresByWeek, shortCrop } from '../app/utils/planning-charts'

const plot = (id: string, area: number, crop = 'Roggen'): ChartPlot => ({ id, number: id, area, crop, category: 'cereals' })
const plots = [plot('1.1', 4), plot('1.2', 1), plot('2.1', 2, 'Soja')]

describe('planning charts', () => {
  it('sums hectares per week and Operation Type, keeping the weeks in between', () => {
    const result = hectaresByWeek([
      { plot_id: '1.1', operation_type: 'tillage', week: '2026-03-02' },
      { plot_id: '1.2', operation_type: 'tillage', week: '2026-03-02' },
      { plot_id: '2.1', operation_type: 'sowing', week: '2026-03-16' },
      { plot_id: '2.1', operation_type: 'harvest', week: null }
    ], plots)

    expect(result.weeks).toEqual(['2026-03-02', '2026-03-09', '2026-03-16'])
    expect(result.types).toEqual(['sowing', 'tillage'])
    expect(result.values.tillage![0]).toEqual({ ha: 5, plots: ['1.1', '1.2'] })
  })

  it('keeps unplanned area of a year apart', () => {
    const { crops, values } = areaByYear(plots, [2026, 2027], (id, year) =>
      year === 2026 ? { crop: 'Roggen', category: 'cereals' } : id === '1.1' ? { crop: 'Soja', category: 'legumes' } : null)

    expect(crops.map(c => c?.crop ?? null)).toEqual(['Roggen', 'Soja', null])
    expect(values.map(v => v.map(s => s.ha))).toEqual([[7, 0], [0, 4], [0, 3]])
  })

  it('weighs balances by area and names the Plots it cannot assess', () => {
    const [rye] = balanceByCrop(plots, new Map([
      ['1.1', { recorded: 10, planned: 20 }],
      ['1.2', { recorded: null, planned: null }]
    ]))

    expect(rye).toEqual({ crop: 'Roggen', recorded: 10, planned: 20, plots: ['1.1'], notAssessed: ['1.2'] })
  })

  it('shortens crop names for the axis', () => {
    expect(['Winterroggen', 'Sommergerste', 'Winterweichweizen', 'Sonnenblumen', 'Sojabohnen'].map(shortCrop))
      .toEqual(['W.Roggen', 'S.Gerste', 'W.Weizen', 'Sonnenbl.', 'Sojabohnen'])
  })
})
