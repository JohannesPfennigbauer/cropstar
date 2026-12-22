import { describe, expect, it } from 'vitest'
import { parsePlanCell, planCellText } from '../app/utils/crop-plan'
import type { PlanCell } from '../app/utils/crop-plan'
import { batchOf, EditHistory } from '../app/utils/planning-edits'
import { pasteCells } from '../app/utils/planning-grid'

const LAND_USES = [
  { code: '145', name: 'WINTERDINKEL (SPELZ)' },
  { code: '142', name: 'WINTERROGGEN' },
  { code: '155', name: 'SOMMERHAFER' }
]
const SEEDS = [
  { id: 's1', name: 'Dinkel Z-Saatgut', variety: 'Ebners Rotkorn', land_use_code: '145' },
  { id: 's2', name: 'Roggen Hofsaat', variety: null, land_use_code: '142' }
]

describe('pasteCells', () => {
  it('repeats a copied cell over a larger selected range', () => {
    const cells = pasteCells([['Dinkel']], { x: 2, y: 1, x1: 3, y1: 2 })

    expect(cells).toEqual([
      { row: 1, column: 2, value: 'Dinkel' },
      { row: 1, column: 3, value: 'Dinkel' },
      { row: 2, column: 2, value: 'Dinkel' },
      { row: 2, column: 3, value: 'Dinkel' }
    ])
  })

  it('repeats a block row by row and pastes a block larger than the range whole', () => {
    expect(pasteCells([['a'], ['b']], { x: 0, y: 0, x1: 0, y1: 3 }).map(c => c.value)).toEqual(['a', 'b', 'a', 'b'])
    expect(pasteCells([['a', 'b'], ['c', 'd']], { x: 5, y: 5, x1: 5, y1: 5 })).toHaveLength(4)
  })
})

describe('plan cells as text', () => {
  const landUses = new Map(LAND_USES.map(l => [l.code, l]))
  const seeds = new Map(SEEDS.map(s => [s.id, s]))

  it('reads back what it writes, so copying between cells keeps Land Use and seed', () => {
    const cell: PlanCell = { landUseCode: '145', seedId: 's1' }
    const text = planCellText(cell, landUses, seeds)

    expect(text).toBe('Winterdinkel (spelz) · Ebners Rotkorn')
    expect(parsePlanCell(text, LAND_USES, SEEDS)).toEqual(cell)
    expect(parsePlanCell(planCellText({ landUseCode: '142', seedId: 's2' }, landUses, seeds), LAND_USES, SEEDS))
      .toEqual({ landUseCode: '142', seedId: 's2' })
  })

  it('understands text pasted from elsewhere by name or AMA code, and clears on empty text', () => {
    expect(parsePlanCell('winterroggen', LAND_USES, SEEDS)).toEqual({ landUseCode: '142', seedId: null })
    expect(parsePlanCell('155', LAND_USES, SEEDS)).toEqual({ landUseCode: '155', seedId: null })
    expect(parsePlanCell('  ', LAND_USES, SEEDS)).toBeNull()
  })

  it('refuses names it does not know and seed for another Land Use', () => {
    expect(parsePlanCell('Mais', LAND_USES, SEEDS)).toBe('unknown')
    expect(parsePlanCell('Winterroggen · Ebners Rotkorn', LAND_USES, SEEDS)).toBe('unknown')
  })
})

describe('edit batches and history', () => {
  type Edit = { key: string, value: string | null }
  const batch = (changes: { key: string, before: string | null, after: string | null }[]) =>
    batchOf(changes, key => key, (a, b) => a === b, (key, value): Edit => ({ key, value }))

  it('keeps one edit per key, leaves out what did not change and undoes to the first value', () => {
    const result = batch([
      { key: 'a', before: null, after: 'x' },
      { key: 'a', before: 'x', after: 'y' },
      { key: 'b', before: 'z', after: 'z' }
    ])

    expect(result.edits).toEqual([{ key: 'a', value: 'y' }])
    expect(result.inverse).toEqual([{ key: 'a', value: null }])
  })

  it('undoes and redoes in order, and a new batch after an undo cannot be redone over', () => {
    const history = new EditHistory<Edit>()
    history.record(batch([{ key: 'a', before: null, after: 'x' }]))
    history.record(batch([{ key: 'b', before: null, after: 'y' }]))

    expect(history.undo()).toEqual([{ key: 'b', value: null }])
    expect(history.redo()).toEqual([{ key: 'b', value: 'y' }])
    expect(history.undo()).toEqual([{ key: 'b', value: null }])
    history.record(batch([{ key: 'c', before: null, after: 'z' }]))
    expect(history.canRedo).toBe(false)
    expect(history.undo()).toEqual([{ key: 'c', value: null }])
    expect(history.undo()).toEqual([{ key: 'a', value: null }])
    expect(history.undo()).toBeNull()
  })

  it('records nothing for a batch without edits', () => {
    const history = new EditHistory<Edit>()
    history.record(batch([{ key: 'a', before: 'x', after: 'x' }]))

    expect(history.canUndo).toBe(false)
  })
})
