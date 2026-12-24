import { describe, expect, it } from 'vitest'
import { applies, figureCells, parseInput, statedText, type BalancePlan, type Words } from '../app/utils/fertilisation-plan'
import { foldColumn, visibleColumns, type GridColumn, type GridGroup } from '../app/utils/planning-grid'

const words: Words = {
  t: key => key.split('.').pop()!,
  number: value => String(value).replace('.', ','),
  locale: 'de-AT',
  sources: []
}
const lists = { predecessorClasses: [{ key: 'gruenbrache', label: 'Grünbrache mehrjährig', credit: 30 }] }

const figure = (value: number | null, missing: string[] = []) => ({ value, citation: null, rule: null, missing })

function plan(planned: Record<string, unknown> = {}, recorded: Record<string, unknown> = {}): BalancePlan {
  const row = {
    plot: { kg_number: 13029, ackerzahl: null },
    excluded: false,
    crop: null,
    details: { legume_cap_condition: false },
    has_yield_levels: false,
    variant_options: [],
    legume_condition_applies: false,
    carry_basis: 'not_participating',
    cap: figure(130),
    credit: figure(20),
    credit_parts: [],
    carry: figure(0),
    allowed: figure(110),
    applied: figure(40),
    applied_parts: [],
    removal: figure(60),
    removal_detail: { basis: null },
    balance_per_ha: figure(0),
    exceeded_by: null,
    missing: []
  }
  return { plot_id: 'p', assumption: null, recorded: { ...row, ...recorded }, planned: { ...row, ...planned } } as unknown as BalancePlan
}

describe('the fertilisation cells', () => {
  it('reads recorded → with plan, and only once when nothing is open', () => {
    const open = figureCells(plan({ balance_per_ha: figure(25) }, { balance_per_ha: figure(-30) }), words)
    const none = figureCells(plan(), words)

    expect(open.balance?.text).toBe('-30,0 → 25,0')
    expect(none.balance?.text).toBe('0,0')
  })

  it('leaves out what does not apply to the Plot', () => {
    const cells = figureCells(plan(), words)

    for (const column of ['level', 'variant', 'legume', 'cap', 'capSource', 'carry'] as const) {
      expect(applies(column, plan()), column).toBe(false)
      expect(cells[column], column).toBeUndefined()
    }
    expect(applies('legume', plan({ legume_condition_applies: true }))).toBe(true)
  })

  it('marks a chosen level without reason and counts it in the folded group', () => {
    const cells = figureCells(plan({ has_yield_levels: true, details: { yield_level: 'low' } }), words)

    expect(cells.level?.warn).toBe(true)
    expect(cells.reason).toMatchObject({ text: 'open', warn: true })
    expect(cells.detailStub?.warn).toBe(true)
  })

  it('reads typed and pasted texts, and clears with an empty one', () => {
    const p = plan({ variant_options: [{ key: 'sommerbraugerste', label: 'Sommerbraugerste' }] })

    expect(parseInput('variant', 'sommerbraugerste', p, words, lists)).toBe('sommerbraugerste')
    expect(parseInput('predecessor', 'Grünbrache mehrjährig', p, words, lists)).toBe('gruenbrache')
    expect(parseInput('carry', '12,5', p, words, lists)).toBe(12.5)
    expect(parseInput('legume', 'Ja', p, words, lists)).toBe(true)
    expect(parseInput('legume', '', p, words, lists)).toBe(false)
    expect(parseInput('note', '', p, words, lists)).toBeNull()
    expect(parseInput('kg', '13a', p, words, lists)).toBeUndefined()
    expect(parseInput('predecessor', 'Weizen', p, words, lists)).toBeUndefined()
  })

  it('copies the statement, not the derived figure', () => {
    const p = plan({ details: { predecessor_class: 'gruenbrache', starting_carry: '12.5' } })

    expect(statedText('predecessor', p, words, lists)).toBe('Grünbrache mehrjährig')
    expect(statedText('carry', p, words, lists)).toBe('12,5')
    expect(statedText('predecessor', plan(), words, lists)).toBe('')
  })
})

describe('a group with a stand-in column', () => {
  const column = (key: string, group?: string): GridColumn<unknown> => ({ key, title: key, width: 50, group, value: () => '' })
  const columns = [column('plot'), column('stub', 'details'), column('a', 'details'), column('b', 'details')]
  const groups: GridGroup[] = [{ key: 'details', title: 'Details', summary: 'stub', stub: true }]
  const keys = (folded: string[]) => visibleColumns(columns, groups, new Set(folded)).map(c => c.key)

  it('shows the stand-in only while folded and folds from its first column', () => {
    expect(keys(['details'])).toEqual(['plot', 'stub'])
    expect(keys([])).toEqual(['plot', 'a', 'b'])
    expect(foldColumn(columns, groups[0]!, new Set(['details']))).toBe('stub')
    expect(foldColumn(columns, groups[0]!, new Set())).toBe('a')
  })
})
