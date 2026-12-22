import { describe, expect, it } from 'vitest'
import type { PlanOperation } from '../app/utils/operations-plan'
import {
  cellChanges, copyOf, likelyWeekYear, mondayOfWeek, slotsByPlot, weekBetween, weekLabel
} from '../app/utils/operations-plan'

function op(plot: string, week: string | null, implement: string, done = false): PlanOperation {
  return {
    operation_id: `${plot}-${implement}-${week}`,
    task_id: 't',
    plot_id: plot,
    operation_type: 'tillage',
    planned_week: week,
    planned_details: { type: 'tillage', implement: implement as never },
    done,
    performed_on: done ? week : null,
    actual_details: null,
    task: { priority: 'none' }
  } as PlanOperation
}

describe('calendar weeks of a Harvest Year', () => {
  it('puts autumn work before the harvest and harvests in the year itself', () => {
    expect(likelyWeekYear(40, 2026, 'sowing')).toBe(2025)
    expect(likelyWeekYear(40, 2026, 'harvest')).toBe(2026)
    expect(likelyWeekYear(14, 2026, 'sowing')).toBe(2026)
    // Between its neighbours in the row.
    expect(likelyWeekYear(36, 2026, 'mulching', '2026-08-03', '2026-09-28')).toBe(2026)
  })

  it('names weeks, with the year only when it differs, and refuses a week 53 that is not there', () => {
    expect(weekLabel('2026-03-30', 2026)).toBe('KW 14')
    expect(weekLabel('2025-09-29', 2026)).toBe('KW 40/25')
    expect(mondayOfWeek(2027, 53)).toBeNull()
    expect(mondayOfWeek(2026, 53)).toBe('2026-12-28')
  })

  it('inserts between two weeks', () => {
    expect(weekBetween('2026-03-30', '2026-04-27')).toBe('2026-04-13')
    expect(weekBetween('2026-03-30', null)).toBe('2026-04-06')
    expect(weekBetween(null, '2026-03-30')).toBe('2026-03-23')
  })
})

describe('pasting Operations', () => {
  const ops = [op('a', '2026-03-30', 'cultivator'), op('b', '2026-03-02', 'plough', true)]
  const byPlot = slotsByPlot(ops, [{
    plot_id: 'c',
    operation_type: 'tillage',
    planned_week: '2025-09-29',
    planned_details: null,
    origin: { kind: 'history', harvest_year: 2025, plot: '1.1' }
  }])
  const copied = copyOf(op('x', '2025-09-29', 'roller'), 2026)
  const lookup = (text: string) => text === 'roller' ? copied : text === 'cultivator' ? copyOf(ops[0]!, 2026) : undefined
  let n = 0
  const run = (changes: Parameters<typeof cellChanges>[0]) => cellChanges(changes, byPlot, lookup, 2026, () => `new-${n++}`)

  it('replaces an Operation, adds in free cells and keeps the week\'s year relative', () => {
    const { changes } = run([
      { plotId: 'a', index: 0, value: 'roller' },
      { plotId: 'c', index: 3, value: 'roller' }
    ])

    expect(changes.map(c => [c.plotId, c.operationId.startsWith('new'), c.after?.planned_week])).toEqual([
      ['a', false, '2025-09-29'],
      ['c', true, '2025-09-29']
    ])
  })

  it('leaves Done Operations, plans the Plot has and unknown texts alone', () => {
    const result = run([
      { plotId: 'b', index: 0, value: null },
      { plotId: 'a', index: 1, value: 'cultivator' },
      { plotId: 'a', index: 2, value: 'whatever' }
    ])

    expect(result).toEqual({ changes: [], unknown: 1 })
  })

  it('adds the Operation when pasted onto a Suggestion', () => {
    const { changes } = run([{ plotId: 'c', index: 0, value: 'roller' }])

    expect(changes.map(c => [c.before, c.after?.planned_week])).toEqual([[null, '2025-09-29']])
  })

  it('deletes an Operation', () => {
    expect(run([{ plotId: 'a', index: 0, value: null }]).changes.map(c => c.after)).toEqual([null])
  })
})
