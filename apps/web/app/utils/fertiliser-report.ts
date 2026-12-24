import type { Schemas } from '@cropstar/api-client'

export type BalanceRow = Schemas['BalanceRowOut']
export type Figure = Schemas['FigureOut']
export type MissingItem = Schemas['MissingOut']
export type Citation = Schemas['CitationOut']
export type Source = Schemas['SourceOut']

/** kg N rounded to one decimal, as the legal tables read: "45,5". */
export function kgN(value: number, locale: string): string {
  return new Intl.NumberFormat(locale, { minimumFractionDigits: 1, maximumFractionDigits: 1 }).format(value)
}

/** A figure for the table: the number, or null when it cannot be assessed. */
export function figureText(figure: Figure, locale: string): string | null {
  return figure.value === null ? null : kgN(figure.value, locale)
}

/** "NAPV, Anlage 3 Abschn. I Tab. 2", with the rule's own remark if it has one; for tooltips. */
export function citationShort(citation: Citation, sources: Source[]): string {
  const source = sources.find(s => s.id === citation.source_id)
  const head = source ? `${source.short}, ${citation.ref}` : citation.ref
  return citation.note ? `${head} – ${citation.note}` : head
}

/** "NAPV …, Anlage 3 Abschn. I Tab. 2", with the rule's own remark if it has one. */
export function citationText(citation: Citation, sources: Source[]): string {
  const source = sources.find(s => s.id === citation.source_id)
  const head = source ? `${source.citation}, ${citation.ref}` : citation.ref
  return citation.note ? `${head} – ${citation.note}` : head
}

/** Columns of the field balance, after Field.Plot, crop and area, which are always shown. */
export type Column
  = | 'kg' | 'ackerzahl' | 'table'
    | 'yield' | 'moisture' | 'protein' | 'level'
    | 'cap' | 'credit' | 'carry' | 'allowed'
    | 'applied' | 'removal' | 'balance' | 'balancePlot'

export type GroupKey = 'location' | 'harvest' | 'measure' | 'balance'

export interface Group {
  key: GroupKey
  columns: Column[]
  /** The one column a folded group still shows. */
  summary: Column
}

/** The columns by topic; each topic folds to its key figure so the table stays narrow. */
export const GROUPS: Group[] = [
  { key: 'location', columns: ['kg', 'ackerzahl', 'table'], summary: 'kg' },
  { key: 'harvest', columns: ['yield', 'moisture', 'protein', 'level'], summary: 'yield' },
  { key: 'measure', columns: ['cap', 'credit', 'carry', 'allowed'], summary: 'allowed' },
  { key: 'balance', columns: ['applied', 'removal', 'balance', 'balancePlot'], summary: 'balance' }
]

export function shownColumns(group: Group, open: boolean): Column[] {
  return open ? group.columns : [group.summary]
}

/** The topic a column belongs to; none for the crop column, which is always shown. */
export function groupOf(column: EditableColumn): Group | undefined {
  return GROUPS.find(group => (group.columns as string[]).includes(column))
}

/** Cells edited in place; "variant" sits in the crop column. */
export type EditableColumn = 'kg' | 'ackerzahl' | 'yield' | 'moisture' | 'protein' | 'level' | 'variant' | 'cap' | 'credit' | 'carry'

export type FixAction
  = | { kind: 'cell', column: EditableColumn }
    | { kind: 'input' }
    | { kind: 'task' }
    | { kind: 'settings' }

const CELLS: Partial<Record<MissingItem['what'], EditableColumn>> = {
  kg_number: 'kg',
  yield: 'yield',
  moisture: 'moisture',
  crude_protein: 'protein',
  crop_variant: 'variant',
  crop_not_listed: 'cap',
  predecessor: 'credit',
  predecessor_land_use: 'credit',
  predecessor_details: 'credit',
  cover_crop: 'credit',
  carry_start: 'carry'
}

const SETTINGS: MissingItem['what'][] = [
  'irrigation_unstated',
  'oepul16_factor',
  'animals_unstated',
  'organic_unstated',
  'rotation_unstated'
]

/** What only the whole farm misses; the rest is already listed with its Plot. */
const WHOLE_FARM_ONLY: MissingItem['what'][] = [
  'fertiliser_origin',
  'animals_unstated',
  'organic_unstated',
  'rotation_unstated',
  'animal_n'
]

export function wholeFarmMissing(items: MissingItem[]): MissingItem[] {
  return items.filter(item => WHOLE_FARM_ONLY.includes(item.what))
}

/**
 * Where the farmer fixes a missing item: a cell of the table, the Farm Input, the Operation's
 * Task or the Farm Year Settings. Others (rules or mappings Cropstar lacks) have no action.
 */
export function fixAction(item: MissingItem): FixAction | null {
  const column = CELLS[item.what]
  if (column) return { kind: 'cell', column }
  if (SETTINGS.includes(item.what)) return { kind: 'settings' }
  if (item.farm_input_id) return { kind: 'input' }
  if (item.task_id) return { kind: 'task' }
  return null
}

/** Each missing item once per Plot, in the order the report gives them. */
export function uniqueMissing(rows: BalanceRow[]): { row: BalanceRow, item: MissingItem }[] {
  const seen = new Set<string>()
  const result: { row: BalanceRow, item: MissingItem }[] = []
  for (const row of rows) {
    for (const item of row.missing) {
      const key = [row.plot.id, item.what, item.operation_id, item.farm_input_id, item.plot_id].join('|')
      if (seen.has(key)) continue
      seen.add(key)
      result.push({ row, item })
    }
  }
  return result
}

/** Rows that cannot be assessed in full; excluded rows only by what was applied on them. */
export function incompleteRows(rows: BalanceRow[]): BalanceRow[] {
  return rows.filter(row => row.missing.length > 0)
}
