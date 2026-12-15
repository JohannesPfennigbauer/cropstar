import { describe, expect, it } from 'vitest'
import {
  citationText,
  figureText,
  fixAction,
  GROUPS,
  incompleteRows,
  kgN,
  shownColumns,
  uniqueMissing,
  wholeFarmMissing
} from '../app/utils/fertiliser-report'
import { parseDecimal } from '../app/utils/inline-edit'
import type { BalanceRow, MissingItem } from '../app/utils/fertiliser-report'

const SOURCES = [{
  id: 'napv',
  citation: 'NAPV, BGBl. II Nr. 495/2022',
  url: 'https://www.ris.bka.gv.at/',
  retrieved_on: '2026-12-15',
  note: ''
}]

function missing(what: MissingItem['what'], refs: Partial<MissingItem> = {}): MissingItem {
  return { what, operation_id: null, task_id: null, farm_input_id: null, farm_input_name: null, plot_id: null, ...refs }
}

function row(id: string, items: MissingItem[], excluded = false): BalanceRow {
  return { plot: { id }, excluded, missing: items } as unknown as BalanceRow
}

describe('figures', () => {
  it('reads kg N with one decimal in the locale', () => {
    expect(kgN(45.5, 'de-AT')).toBe('45,5')
    expect(kgN(-21.66, 'en-GB')).toBe('-21.7')
  })

  it('has no number when the figure cannot be assessed, never 0', () => {
    expect(figureText({ value: null, citation: null, rule: null, missing: ['yield'] }, 'de-AT')).toBeNull()
    expect(figureText({ value: 0, citation: null, rule: null, missing: [] }, 'de-AT')).toBe('0,0')
  })
})

describe('citationText', () => {
  it('names the source, the place in it and the rule’s remark', () => {
    expect(citationText({ source_id: 'napv', ref: 'Anlage 3 Abschn. I Tab. 2', note: null }, SOURCES))
      .toBe('NAPV, BGBl. II Nr. 495/2022, Anlage 3 Abschn. I Tab. 2')
    expect(citationText({ source_id: 'napv', ref: '§ 1 Abs. 2 Z 14', note: 'Auslegung Cropstar' }, SOURCES))
      .toBe('NAPV, BGBl. II Nr. 495/2022, § 1 Abs. 2 Z 14 – Auslegung Cropstar')
  })
})

describe('fixAction', () => {
  it('sends KG number and harvest values to their cell in the table', () => {
    expect(fixAction(missing('kg_number'))).toEqual({ kind: 'cell', column: 'kg' })
    expect(fixAction(missing('crude_protein', { operation_id: 'o', task_id: 't' }))).toEqual({ kind: 'cell', column: 'protein' })
    expect(fixAction(missing('moisture', { operation_id: 'o', task_id: 't' }))).toEqual({ kind: 'cell', column: 'moisture' })
    expect(fixAction(missing('yield'))).toEqual({ kind: 'cell', column: 'yield' })
  })

  it('sends the rest to the Farm Input or the Task', () => {
    expect(fixAction(missing('fertiliser_category', { farm_input_id: 'f' }))).toEqual({ kind: 'input' })
    expect(fixAction(missing('amount', { operation_id: 'o', task_id: 't' }))).toEqual({ kind: 'task' })
  })

  it('sends stated details to their cell and irrigation to the farm settings', () => {
    expect(fixAction(missing('crop_variant'))).toEqual({ kind: 'cell', column: 'variant' })
    expect(fixAction(missing('predecessor_details', { plot_id: 'p' }))).toEqual({ kind: 'cell', column: 'credit' })
    expect(fixAction(missing('cover_crop', { operation_id: 'o' }))).toEqual({ kind: 'cell', column: 'credit' })
    expect(fixAction(missing('crop_not_listed'))).toEqual({ kind: 'cell', column: 'cap' })
    expect(fixAction(missing('irrigation_unstated'))).toEqual({ kind: 'settings' })
    expect(fixAction(missing('carry_start'))).toEqual({ kind: 'cell', column: 'carry' })
    expect(fixAction(missing('oepul16_factor'))).toEqual({ kind: 'settings' })
  })

  it('has no action for what Cropstar lacks itself', () => {
    expect(fixAction(missing('rules'))).toBeNull()
    expect(fixAction(missing('land_use'))).toBeNull()
  })
})

describe('column groups', () => {
  it('fold to their key figure', () => {
    const shown = GROUPS.map(group => shownColumns(group, false))

    expect(shown).toEqual([['kg'], ['yield'], ['allowed'], ['balance']])
    expect(shownColumns(GROUPS[1]!, true)).toEqual(['yield', 'moisture', 'protein', 'level'])
  })
})

describe('parseDecimal', () => {
  it('reads comma and point, and empty as no value', () => {
    expect(parseDecimal('12,5')).toBe(12.5)
    expect(parseDecimal(' 13.25 ')).toBe(13.25)
    expect(parseDecimal('13029')).toBe(13029)
    expect(parseDecimal('')).toBeNull()
  })

  it('refuses what is not a number', () => {
    expect(parseDecimal('12,5 %')).toBeNaN()
    expect(parseDecimal('1.000,5')).toBeNaN()
  })
})

describe('the incomplete list', () => {
  it('lists each missing item once per Plot, also what was applied on an excluded Plot', () => {
    const kg = missing('kg_number')
    const rows = [
      row('a', [kg, kg, missing('yield')]),
      row('b', []),
      row('c', [missing('fertiliser_contents', { farm_input_id: 'f' })], true),
      row('d', [kg])
    ]

    const listed = uniqueMissing(incompleteRows(rows))

    expect(listed.map(({ row, item }) => `${row.plot.id}:${item.what}`)).toEqual([
      'a:kg_number',
      'a:yield',
      'c:fertiliser_contents',
      'd:kg_number'
    ])
  })

  it('adds only the whole farm’s own gaps, which the settings or the Farm Input fix', () => {
    const items = [
      missing('fertiliser_origin', { farm_input_id: 'f' }),
      missing('amount', { operation_id: 'o', task_id: 't' }),
      missing('rotation_unstated')
    ]

    const listed = wholeFarmMissing(items)

    expect(listed.map(item => item.what)).toEqual(['fertiliser_origin', 'rotation_unstated'])
    expect(listed.map(fixAction)).toEqual([{ kind: 'input' }, { kind: 'settings' }])
  })
})
