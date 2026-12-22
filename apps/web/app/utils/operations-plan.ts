/**
 * Mode 2 of the Planning page: a Harvest Year's Operations per Plot, by calendar week. Pure:
 * sorting, weeks, and what a typed, pasted or deleted cell means.
 */
import type { Schemas } from '@cropstar/api-client'
import { addDaysIso, isoWeek, weekStartIso } from './dates'
import type { PlanningRow } from './planning'

export type PlanOperation = Schemas['PlannedOperationOut']
export type OperationState = Schemas['OperationState']
export type OperationEdit = Schemas['OperationStateEdit']
export type OperationSuggestion = Schemas['OperationSuggestionOut']

/** One Operation column of a Plot: an Operation, or a Suggestion not yet taken. */
export type Slot
  = | { operation: PlanOperation, suggestion?: undefined }
    | { operation?: undefined, suggestion: OperationSuggestion }

/** What an Operation cell shows; cells render outside the app and get plain data only. */
export interface OperationCellData {
  title: string
  detail: string
  week: string
  tip: string
  done: boolean
  suggestion: boolean
}

export type OperationRow = PlanningRow & {
  cells: OperationCellData[]
  editable: boolean
  actions: Record<'add' | 'insert' | 'edit' | 'tick' | 'untick' | 'confirm', string>
}

/** Planned, or for a Done Operation the week it was performed. */
export function shownWeek(op: PlanOperation): string | null {
  return op.done && op.performed_on ? weekStartIso(op.performed_on) : op.planned_week
}

export function slotWeek(slot: Slot): string | null {
  return slot.operation ? shownWeek(slot.operation) : slot.suggestion.planned_week
}

/** Each Plot's Operations and Suggestions in week order, undated ones last. */
export function slotsByPlot(operations: PlanOperation[], suggestions: OperationSuggestion[] = []): Map<string, Slot[]> {
  const byPlot = new Map<string, Slot[]>()
  const add = (plotId: string, slot: Slot) => byPlot.set(plotId, [...byPlot.get(plotId) ?? [], slot])
  for (const operation of operations) add(operation.plot_id, { operation })
  for (const suggestion of suggestions) add(suggestion.plot_id, { suggestion })
  const key = (slot: Slot) => [
    slotWeek(slot) ?? '9999',
    (slot.operation ?? slot.suggestion).operation_type,
    slot.operation?.operation_id ?? ''
  ].join('|')
  for (const list of byPlot.values()) list.sort((a, b) => key(a).localeCompare(key(b)))
  return byPlot
}

/** A new Operation as suggested. */
export function stateFromSuggestion(suggestion: OperationSuggestion): OperationState {
  return {
    operation_type: suggestion.operation_type,
    planned_week: suggestion.planned_week,
    planned_details: suggestion.planned_details,
    done: false,
    performed_on: null,
    task: null
  }
}

/** How an existing Operation is, as the API takes it back; what undo restores. */
export function stateOf(op: PlanOperation): OperationState {
  return {
    operation_type: op.operation_type,
    planned_week: op.planned_week,
    planned_details: op.planned_details,
    done: op.done,
    performed_on: op.done ? op.performed_on : null,
    task: op.task
  }
}

/** The same type, week and Planned Details; what bundles into one Task. */
export function samePlan(a: Pick<OperationState, 'operation_type' | 'planned_week' | 'planned_details'>, b: Pick<OperationState, 'operation_type' | 'planned_week' | 'planned_details'>): boolean {
  return a.operation_type === b.operation_type
    && a.planned_week === b.planned_week
    && canonical(a.planned_details) === canonical(b.planned_details)
}

function canonical(details: object | null | undefined): string {
  const entries = Object.entries(details ?? {}).filter(([, value]) => value !== null && value !== undefined && value !== '')
  return JSON.stringify(entries.sort(([a], [b]) => a.localeCompare(b)))
}

export function sameState(a: OperationState | null, b: OperationState | null): boolean {
  if (!a || !b) return a === b
  return samePlan(a, b) && a.done === b.done && (a.performed_on ?? null) === (b.performed_on ?? null)
}

// ── Calendar weeks ────────────────────────────────────────────────────────

/** The year the ISO week of `iso` belongs to. */
export function isoWeekYear(iso: string): number {
  return Number(addDaysIso(weekStartIso(iso), 3).slice(0, 4))
}

/** The Monday of week `week` of `year`; null when that year has no such week. */
export function mondayOfWeek(year: number, week: number): string | null {
  if (!Number.isInteger(week) || week < 1 || week > 53) return null
  const monday = addDaysIso(weekStartIso(`${year}-01-04`), (week - 1) * 7)
  return isoWeek(monday) === week ? monday : null
}

/**
 * The year a calendar week of a Harvest Year most likely means: autumn weeks of work before
 * the harvest lie in the year before. A week between the neighbouring Operations wins.
 */
export function likelyWeekYear(week: number, harvestYear: number, operationType: string | null, after?: string | null, before?: string | null): number {
  if (after || before) {
    const between = [harvestYear - 1, harvestYear].find((year) => {
      const monday = mondayOfWeek(year, week)
      return monday && (!after || monday >= after) && (!before || monday <= before)
    })
    if (between) return between
  }
  if (operationType === 'harvest') return harvestYear
  return week >= 31 ? harvestYear - 1 : harvestYear
}

/** "KW 14", or "KW 40/25" for a week outside the Harvest Year's own calendar year. */
export function weekLabel(monday: string | null, harvestYear: number): string {
  if (!monday) return ''
  const year = isoWeekYear(monday)
  return `KW ${isoWeek(monday)}${year === harvestYear ? '' : `/${String(year).slice(2)}`}`
}

/** A week for an Operation inserted between two, or after or before the only neighbour. */
export function weekBetween(previous: string | null | undefined, next: string | null | undefined): string | null {
  if (previous && next) {
    const weeks = Math.floor((Date.parse(next) - Date.parse(previous)) / 604_800_000 / 2)
    return addDaysIso(previous, weeks * 7)
  }
  if (previous) return addDaysIso(previous, 7)
  if (next) return addDaysIso(next, -7)
  return null
}

/** The day proposed when ticking: today in the planned week, else the planned date or Monday. */
export function doneDateFor(op: PlanOperation, today: string): string {
  if (op.planned_week && weekStartIso(today) === op.planned_week) return today
  return op.task.due_date ?? op.planned_week ?? today
}

// ── Changing cells ────────────────────────────────────────────────────────

/** What a cell's text stands for when copied: the plan, without its week's year. */
export interface CopiedPlan {
  operation_type: string
  planned_details: OperationState['planned_details']
  week: number | null
  /** Calendar year of the week minus Harvest Year. */
  yearOffset: number
}

export function copyOf(op: Pick<PlanOperation, 'operation_type' | 'planned_details' | 'planned_week'>, harvestYear: number): CopiedPlan {
  return {
    operation_type: op.operation_type,
    planned_details: op.planned_details,
    week: op.planned_week ? isoWeek(op.planned_week) : null,
    yearOffset: op.planned_week ? isoWeekYear(op.planned_week) - harvestYear : 0
  }
}

export interface CellChange {
  plotId: string
  /** The Operation column, from 0. */
  index: number
  value: string | null
}

export interface OperationChange {
  operationId: string
  plotId: string
  before: OperationState | null
  after: OperationState | null
}

/**
 * What pasting, filling or deleting cells means. A value pasted onto an Operation replaces its
 * plan, onto a free or suggested cell adds one (unless the Plot already has that very plan);
 * Done Operations stay as they are.
 */
export function cellChanges(
  changes: CellChange[],
  byPlot: Map<string, Slot[]>,
  lookup: (text: string) => CopiedPlan | undefined,
  harvestYear: number,
  newId: () => string
): { changes: OperationChange[], unknown: number } {
  const result: OperationChange[] = []
  const added: { plotId: string, state: OperationState }[] = []
  let unknown = 0
  for (const change of changes) {
    const slots = byPlot.get(change.plotId) ?? []
    const ops = slots.flatMap(slot => slot.operation ?? [])
    const existing = slots[change.index]?.operation
    if (existing?.done) continue
    if (change.value === null) {
      if (existing) result.push({ operationId: existing.operation_id, plotId: change.plotId, before: stateOf(existing), after: null })
      continue
    }
    const copied = lookup(change.value)
    if (!copied) {
      unknown++
      continue
    }
    const state: OperationState = {
      operation_type: copied.operation_type,
      planned_details: copied.planned_details,
      planned_week: copied.week === null ? null : mondayOfWeek(harvestYear + copied.yearOffset, copied.week),
      done: false,
      performed_on: null,
      task: existing?.task ?? null
    }
    if (existing) {
      if (!samePlan(existing, state)) result.push({ operationId: existing.operation_id, plotId: change.plotId, before: stateOf(existing), after: state })
      continue
    }
    if (ops.some(op => samePlan(op, state)) || added.some(a => a.plotId === change.plotId && samePlan(a.state, state))) continue
    added.push({ plotId: change.plotId, state })
    result.push({ operationId: newId(), plotId: change.plotId, before: null, after: state })
  }
  return { changes: result, unknown }
}

/** A random UUID; `crypto.randomUUID` needs HTTPS, which a self-hosted instance may lack. */
export function newOperationId(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(16))
  bytes[6] = (bytes[6]! & 0x0F) | 0x40
  bytes[8] = (bytes[8]! & 0x3F) | 0x80
  const hex = [...bytes].map(b => b.toString(16).padStart(2, '0')).join('')
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`
}
