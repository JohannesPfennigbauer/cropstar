/**
 * Mode 3 of the Planning page: what a Plot's cells show from the recorded and the Planned
 * Balance, which of them apply to it, and what typed, pasted or picked values mean. Pure:
 * translation and number formatting come in.
 */
import type { Schemas } from '@cropstar/api-client'
import type { OperationRow } from './operations-plan'
import { citationShort, kgN } from './fertiliser-report'
import { parseDecimal } from './inline-edit'
import { landUseLabel } from './land-use'

export type BalancePlan = Schemas['FertilisationRowOut']
type Figure = Schemas['FigureOut']
type Missing = Schemas['MissingOut']['what']

/** The columns a farmer states per Plot (kg, ackerzahl: per Field). */
export const INPUT_COLUMNS = ['kg', 'ackerzahl', 'note', 'predecessor', 'coverCrop', 'carry', 'level', 'reason', 'variant', 'legume', 'cap', 'capSource'] as const
export type InputColumn = typeof INPUT_COLUMNS[number]
export type FertilisationColumn = InputColumn | 'applied' | 'allowed' | 'yield' | 'balance' | 'plotStub' | 'detailStub'

export const PLOT_GROUP: InputColumn[] = ['kg', 'ackerzahl', 'note']
export const DETAIL_GROUP: InputColumn[] = ['reason', 'variant', 'legume', 'cap', 'capSource']

/** Where a fix from the field balance report lands, by the report's column. */
export const REPORT_COLUMNS: Record<string, FertilisationColumn> = {
  level: 'level',
  variant: 'variant',
  cap: 'cap',
  credit: 'predecessor',
  carry: 'carry'
}

/** The columns where the Plot is missing something, in the order of the grid. */
const GAPS: Partial<Record<Missing, FertilisationColumn>> = {
  kg_number: 'kg',
  predecessor: 'predecessor',
  predecessor_land_use: 'predecessor',
  predecessor_details: 'predecessor',
  cover_crop: 'coverCrop',
  carry_start: 'carry',
  previous_balance: 'carry',
  yield: 'yield',
  moisture: 'yield',
  crop_variant: 'variant',
  crude_protein: 'variant',
  crop_not_listed: 'cap'
}

export interface FigureCellData {
  text: string
  tip: string
  /** Derived from an assumed harvest, or chosen automatically. */
  assumed?: boolean
  /** Something to fill in or to look at. */
  warn?: boolean
  muted?: boolean
}

export type FertilisationRow = OperationRow & {
  plan: BalancePlan | null
  figures: Partial<Record<FertilisationColumn, FigureCellData>>
}

export interface Words {
  t: (key: string, values?: Record<string, unknown>) => string
  number: (value: number) => string
  locale: string
  sources: Schemas['SourceOut'][]
}

export interface Choice { key: string, label: string, hint?: string }

export interface Lists {
  predecessorClasses: Schemas['PredecessorClassOut'][]
}

const COVER = ['none', 'used_over_60', 'unused_over_60'] as const
const LEVELS = ['low', 'medium', 'high1', 'high2', 'high3'] as const

/** Whether the Plot has something to enter or show in this column. */
export function applies(column: FertilisationColumn, plan: BalancePlan | null): boolean {
  if (!plan) return false
  const row = plan.planned
  const d = row.details
  if (row.excluded) return ['kg', 'ackerzahl', 'note', 'applied', 'plotStub'].includes(column)
  switch (column) {
    case 'level': return row.has_yield_levels || Boolean(d.yield_level)
    case 'reason': return row.has_yield_levels || Boolean(d.yield_level_reason)
    case 'variant': return row.variant_options.length > 0 || Boolean(d.crop_variant)
    case 'legume': return row.legume_condition_applies || d.legume_cap_condition
    case 'cap':
    case 'capSource': return row.crop?.basis === 'entered_cap' || row.cap.missing.includes('crop_not_listed') || (d.cap_kg_n_per_ha !== null && d.cap_kg_n_per_ha !== undefined)
    case 'carry': return row.carry_basis !== 'not_participating'
    default: return true
  }
}

/** The values a column offers to choose from; none for free text and numbers. */
export function choicesOf(column: FertilisationColumn, plan: BalancePlan, words: Words, lists: Lists): Choice[] {
  const { t } = words
  switch (column) {
    case 'level': return LEVELS.map(key => ({ key, label: t(`app.fertiliserReport.levels.${key}`) }))
    case 'variant': return plan.planned.variant_options.map(o => ({ key: o.key, label: o.label }))
    case 'predecessor': return lists.predecessorClasses.map(c => ({ key: c.key, label: c.label, hint: `${words.number(c.credit)} kg N/ha` }))
    case 'coverCrop': return COVER.map(key => ({ key, label: t(`app.fertiliserReport.coverCrop.${key}`) }))
    case 'legume': return [{ key: 'yes', label: t('app.planning.fertilisation.yes') }, { key: 'no', label: t('app.planning.fertilisation.no') }]
    default: return []
  }
}

const numeric = (value: number | string | null | undefined): number | null =>
  value === null || value === undefined ? null : Number(value)

/** What the Farm stated, as the API holds it. */
export function statedValue(column: InputColumn | 'yield', plan: BalancePlan): string | number | boolean | null {
  const d = plan.planned.details
  switch (column) {
    case 'kg': return plan.planned.plot.kg_number
    case 'ackerzahl': return plan.planned.plot.ackerzahl
    case 'note': return d.fertilisation_note ?? null
    case 'predecessor': return d.predecessor_class ?? null
    case 'coverCrop': return d.cover_crop_credit ?? null
    case 'carry': return numeric(d.starting_carry)
    case 'level': return d.yield_level ?? null
    case 'reason': return d.yield_level_reason ?? null
    case 'variant': return d.crop_variant ?? null
    case 'legume': return d.legume_cap_condition
    case 'cap': return numeric(d.cap_kg_n_per_ha)
    case 'capSource': return d.cap_source ?? null
    case 'yield': return numeric(d.expected_yield_t_per_ha)
  }
}

/** The plain text of an input cell: the statement, which copying carries to other Plots. */
export function statedText(column: InputColumn, plan: BalancePlan | null, words: Words, lists: Lists): string {
  if (!plan) return ''
  const value = statedValue(column, plan)
  if (value === null || value === false) return ''
  if (column === 'legume') return words.t('app.planning.fertilisation.yes')
  if (column === 'kg' || column === 'ackerzahl') return String(value)
  if (typeof value === 'number') return words.number(value)
  return choicesOf(column, plan, words, lists).find(c => c.key === value)?.label ?? String(value)
}

/**
 * What a typed, pasted or picked text means in a column: the API value, null to clear (back to
 * what Cropstar derives), or undefined when the text means nothing here.
 */
export function parseInput(column: InputColumn, text: string | null, plan: BalancePlan, words: Words, lists: Lists): string | number | boolean | null | undefined {
  const trimmed = (text ?? '').trim()
  if (column === 'legume') {
    const lower = trimmed.toLowerCase()
    if (!lower || ['no', 'nein', words.t('app.planning.fertilisation.no').toLowerCase()].includes(lower)) return false
    if (['yes', 'ja', 'x', words.t('app.planning.fertilisation.yes').toLowerCase()].includes(lower)) return true
    return undefined
  }
  if (!trimmed) return null
  if (column === 'kg' || column === 'ackerzahl') {
    return /^\d+$/.test(trimmed) ? Number(trimmed) : undefined
  }
  if (column === 'carry' || column === 'cap') {
    const value = parseDecimal(trimmed)
    return value === null || Number.isNaN(value) ? undefined : value
  }
  if (column === 'note' || column === 'reason' || column === 'capSource') return trimmed
  const lower = trimmed.toLowerCase()
  return choicesOf(column, plan, words, lists).find(c => c.key.toLowerCase() === lower || c.label.toLowerCase() === lower)?.key
}

export function figureCells(plan: BalancePlan, words: Words): Partial<Record<FertilisationColumn, FigureCellData>> {
  const { t, number, locale, sources } = words
  const { recorded, planned, assumption } = plan
  const d = planned.details
  const cited = (...figures: Figure[]) => [...new Set(figures.flatMap(f => f.citation ? [citationShort(f.citation, sources)] : []))]
  const kg = (value: number | null) => value === null ? '–' : kgN(value, locale)
  const arrow = (before: number, after: number) => before === after ? kg(before) : `${kg(before)} → ${kg(after)}`
  const gaps = new Set(planned.excluded ? [] : planned.missing.map(m => m.what))
  const reasons = (column: FertilisationColumn) =>
    [...gaps].filter(what => GAPS[what] === column).map(what => t(`app.fertiliserReport.missing.${what}`)).join('\n')
  const missingList = (figure: Figure) => figure.missing.map(m => t(`app.fertiliserReport.missing.${m}`))
  const notAssessable = (figure: Figure) => [`${t('app.fertiliserReport.notAssessable')}:`, ...new Set(missingList(figure))].join('\n')
  const open = (column: FertilisationColumn, tip = reasons(column)): FigureCellData =>
    ({ text: t('app.planning.fertilisation.open'), tip, warn: true })
  const assumed = assumptionText(plan, words)
  const assumedYield = assumption !== null && assumption.yield_basis !== 'plot'

  function applied(): FigureCellData {
    const before = recorded.applied.value
    const after = planned.applied.value
    if (before === null || after === null) return { text: '–', tip: notAssessable(planned.applied), warn: true }
    const done = new Set(recorded.applied_parts.map(p => p.operation_id))
    const parts = planned.applied_parts.filter(p => p.effective_n !== null).map(p => t(
      done.has(p.operation_id) ? 'app.planning.fertilisation.part' : 'app.planning.fertilisation.partPlanned',
      { name: p.farm_input?.name ?? t('app.operationTypes.fertilisation'), n: kg(p.effective_n) }
    ))
    const exceeded = planned.exceeded_by === null ? '' : t('app.fertiliserReport.exceeded', { n: kg(planned.exceeded_by) })
    return {
      text: arrow(before, after),
      tip: [t('app.planning.fertilisation.appliedTip'), ...parts, exceeded].filter(Boolean).join('\n'),
      warn: planned.exceeded_by !== null
    }
  }

  function allowed(): FigureCellData {
    const figure = planned.allowed
    if (figure.value === null) return { text: '–', tip: notAssessable(figure), muted: true }
    const sum = t('app.planning.fertilisation.allowedSum', {
      cap: kg(planned.cap.value),
      credit: kg(planned.credit.value),
      carry: kg(planned.carry.value),
      allowed: kg(figure.value)
    })
    return { text: kg(figure.value), tip: [sum, assumed, ...cited(planned.cap)].filter(Boolean).join('\n'), assumed: assumedYield }
  }

  const cover = planned.credit_parts.find(p => p.basis === 'cover_crop')

  function predecessor(): FigureCellData {
    if (planned.credit.value === null) {
      return reasons('predecessor') ? open('predecessor') : { text: '–', tip: notAssessable(planned.credit), muted: true }
    }
    const parts = planned.credit_parts.filter(p => p.basis !== 'cover_crop').map(p =>
      [p.predecessor ? landUseLabel(p.predecessor.land_use_name) : null, p.label].filter(Boolean).join(': '))
    return {
      text: kg(planned.credit.value - (cover?.credit ?? 0)),
      tip: [d.predecessor_class ? t('app.planning.fertilisation.chosen') : t('app.fertiliserReport.creditFromPredecessors'), ...parts, ...cited(planned.credit)].join('\n')
    }
  }

  function coverCrop(): FigureCellData {
    const stated = d.cover_crop_credit
    if (!stated) {
      return reasons('coverCrop') ? open('coverCrop') : { text: '–', tip: t('app.planning.fertilisation.coverUnstated'), muted: true }
    }
    const ignored = d.predecessor_class && stated !== 'none' ? t('app.planning.fertilisation.coverIgnored') : ''
    return {
      text: t(`app.planning.fertilisation.coverShort.${stated}`),
      tip: [t(`app.fertiliserReport.coverCrop.${stated}`), ignored, ...(cover?.citation ? [citationShort(cover.citation, sources)] : [])].filter(Boolean).join('\n'),
      muted: Boolean(ignored)
    }
  }

  function carry(): FigureCellData {
    if (planned.carry.value === null) return open('carry', reasons('carry') || notAssessable(planned.carry))
    const stated = d.starting_carry !== null && d.starting_carry !== undefined
    return {
      text: kg(planned.carry.value),
      tip: [stated ? t('app.planning.fertilisation.chosen') : '', ...cited(planned.carry)].filter(Boolean).join('\n')
    }
  }

  function yieldCell(): FigureCellData {
    if (!assumption) {
      return recorded.yield_t_per_ha === null
        ? (reasons('yield') ? open('yield') : { text: '–', tip: '', muted: true })
        : { text: number(recorded.yield_t_per_ha), tip: t('app.planning.fertilisation.recordedYield') }
    }
    return assumption.yield_t_per_ha === null
      ? open('yield', assumed)
      : { text: number(assumption.yield_t_per_ha), tip: assumed, assumed: assumedYield }
  }

  function level(): FigureCellData {
    if (d.yield_level && !d.yield_level_reason) {
      return { text: t(`app.fertiliserReport.levels.${d.yield_level}`), tip: t('app.planning.fertilisation.needsReason'), warn: true }
    }
    if (!planned.yield_level) return { text: '–', tip: notAssessable(planned.cap), muted: true }
    const fromAssumption = assumedYield && !d.yield_level
    return {
      text: t(`app.fertiliserReport.levels.${planned.yield_level}`),
      tip: [d.yield_level ? t('app.planning.fertilisation.chosen') : t('app.fertiliserReport.levelFromYield'), fromAssumption ? assumed : '', ...(planned.yield_level_citation ? [citationShort(planned.yield_level_citation, sources)] : [])].filter(Boolean).join('\n'),
      assumed: fromAssumption
    }
  }

  function variant(): FigureCellData {
    if (d.crop_variant) {
      return { text: planned.variant_options.find(o => o.key === d.crop_variant)?.label ?? d.crop_variant, tip: t('app.planning.fertilisation.chosen') }
    }
    if (reasons('variant')) return open('variant')
    return { text: planned.crop?.label ?? '–', tip: t('app.planning.fertilisation.automatic'), assumed: true }
  }

  function cap(): FigureCellData {
    const value = numeric(d.cap_kg_n_per_ha)
    if (value === null) return open('cap', reasons('cap') || notAssessable(planned.cap))
    return d.cap_source
      ? { text: number(value), tip: d.cap_source }
      : { text: number(value), tip: t('app.planning.fertilisation.needsSource'), warn: true }
  }

  function capSource(): FigureCellData {
    if (d.cap_source) return { text: d.cap_source, tip: d.cap_source }
    return numeric(d.cap_kg_n_per_ha) === null ? { text: '', tip: '' } : open('capSource', t('app.planning.fertilisation.needsSource'))
  }

  function reason(): FigureCellData {
    if (d.yield_level_reason) return { text: d.yield_level_reason, tip: d.yield_level_reason }
    return d.yield_level ? open('reason', t('app.planning.fertilisation.needsReason')) : { text: '', tip: '' }
  }

  function balance(): FigureCellData {
    if (planned.excluded) return { text: '–', tip: t('app.fertiliserReport.excluded'), muted: true }
    const before = recorded.balance_per_ha.value
    const after = planned.balance_per_ha.value
    if (before === null || after === null) return { text: '–', tip: notAssessable(planned.balance_per_ha), warn: true }
    const sum = t('app.planning.fertilisation.sum', {
      credit: kg(planned.credit.value),
      carry: kg(planned.carry.value),
      applied: kg(planned.applied.value),
      removal: kg(planned.removal.value),
      balance: kg(after)
    })
    return {
      text: arrow(before, after),
      tip: [t('app.planning.fertilisation.balanceTip'), sum, assumed, ...cited(planned.cap, planned.removal)].filter(Boolean).join('\n'),
      assumed: assumedYield
    }
  }

  const field = (value: number | null, column: InputColumn): FigureCellData =>
    value === null ? (reasons(column) ? open(column) : { text: '–', tip: '', muted: true }) : { text: String(value), tip: '' }

  const builders: Record<Exclude<FertilisationColumn, 'plotStub' | 'detailStub'>, () => FigureCellData> = {
    applied,
    allowed,
    predecessor,
    coverCrop,
    carry,
    yield: yieldCell,
    level,
    balance,
    reason,
    variant,
    legume: () => d.legume_cap_condition
      ? { text: t('app.planning.fertilisation.yes'), tip: '' }
      : { text: t('app.planning.fertilisation.no'), tip: '', muted: true },
    cap,
    capSource,
    kg: () => field(planned.plot.kg_number, 'kg'),
    ackerzahl: () => ({
      ...field(planned.plot.ackerzahl, 'ackerzahl'),
      tip: planned.yield_level_unverified ? t('app.planning.fertilisation.ackerzahlUnchecked') : ''
    }),
    note: () => ({ text: d.fertilisation_note ?? '', tip: d.fertilisation_note ?? '' })
  }

  const cells: Partial<Record<FertilisationColumn, FigureCellData>> = {}
  for (const [column, build] of Object.entries(builders) as [keyof typeof builders, () => FigureCellData][]) {
    if (applies(column, plan)) cells[column] = build()
  }
  // A folded group still says, with a dot, that something waits inside it.
  for (const [stub, columns] of [['plotStub', PLOT_GROUP], ['detailStub', DETAIL_GROUP]] as const) {
    const missing = columns.flatMap(column => cells[column]?.warn ? [cells[column]!.tip] : [])
    cells[stub] = missing.length
      ? { text: '●', tip: [t('app.planning.fertilisation.openCount', { count: missing.length }), ...missing].join('\n'), warn: true }
      : { text: '', tip: '' }
  }
  return cells
}

/** What the harvest of a Plot without a recorded one is assumed to be, and where from. */
export function assumptionText(plan: BalancePlan, words: Words): string {
  const { t, number } = words
  const a = plan.assumption
  if (!a) return ''
  if (a.yield_t_per_ha === null) return t('app.planning.fertilisation.noYield')
  const y = number(a.yield_t_per_ha)
  const lines = [
    a.yield_basis === 'plot'
      ? t('app.planning.fertilisation.yieldPlot', { y })
      : a.yield_basis === 'farm_average' && a.average
        ? t('app.planning.fertilisation.yieldAverage', { y, from: a.average.first_year, to: a.average.last_year, count: a.average.plots })
        : a.medium_band
          ? t('app.planning.fertilisation.yieldMedium', { y, low: number(a.medium_band.low), high: number(a.medium_band.high) })
          : ''
  ]
  // Only the NAPV wheat and malting barley tables depend on protein and moisture.
  if (plan.recorded.removal_detail.basis === 'matrix' || plan.recorded.crop?.basis === 'crude_protein') {
    lines.push(t(a.quality_basis === 'farm_average' ? 'app.planning.fertilisation.qualityAverage' : 'app.planning.fertilisation.qualityStandard', {
      moisture: number(a.moisture_percent),
      protein: number(a.crude_protein_percent)
    }))
  }
  return lines.filter(Boolean).join('\n')
}
