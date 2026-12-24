/**
 * The Operations of a Harvest Year's Plots as grid cells, shared by the Planning page's modes 2
 * and 3: what cells show, pasting and deleting, editing one, ticking, Suggestions and undo.
 * Equal Operations share a Task (the API bundles them); Suggestions stand between them until
 * taken (ADR 0005: habit, never quality).
 */
import { batchOf, EditHistory } from '~/utils/planning-edits'
import type { GridChange, GridColumn, GridPick } from '~/utils/planning-grid'
import type { PlanningRow } from '~/utils/planning'
import type { CopiedPlan, OperationCellData, OperationChange, OperationEdit, OperationRow, OperationState, OperationSuggestion, PlanOperation, Slot } from '~/utils/operations-plan'
import {
  cellChanges, copyOf, doneDateFor, newOperationId, sameState, slotsByPlot, slotWeek, stateFromSuggestion, stateOf, weekBetween, weekLabel
} from '~/utils/operations-plan'
import type { OperationDetails, OperationTypeCode } from '~/utils/operation-details'
import { TELLING_DETAIL } from '~/utils/operation-details'
import { shortSource } from '~/utils/sources'
import OperationCell from '~/components/app/planning/OperationCell.vue'

type Planned = Pick<PlanOperation, 'operation_type' | 'planned_details' | 'planned_week'>
type Rect = { left: number, top: number, bottom: number }

interface Options {
  farmId: () => string
  year: () => number
  rows: () => PlanningRow[]
  /** Only these Operations; every type when omitted. New ones then get this type. */
  only?: OperationTypeCode
  /** After a change was saved, e.g. to recalculate balances. */
  changed?: () => unknown
  /** After an edit entered the undo history, for pages that undo more than Operations. */
  recorded?: () => void
}

export interface Editing {
  plotId: string
  operation: PlanOperation | null
  rect: Rect
  initial: { type: OperationTypeCode | null, details: OperationDetails | null, week: string | null }
  neighbours: { previous?: string | null, next?: string | null }
}

export async function useOperationGrid(options: Options) {
  const { t, te } = useI18n()
  const api = useApi()
  const toast = useToast()
  const { day, decimal } = useFormat()
  const { summary } = useOperationDetails()

  // Awaited only at the end: composables called after an await would lose the Nuxt context.
  const loading = useAsyncData(
    () => `planning-operations-${options.only ?? 'all'}-${options.farmId()}-${options.year()}`,
    async () => (await api.GET('/api/farms/{farm_id}/harvest-years/{year}/planning/operations', {
      params: { path: { farm_id: options.farmId(), year: options.year() } }
    })).data ?? null,
    { watch: [options.year] }
  )
  const { data: plan, refresh } = loading
  const { data: farmInputs } = useFarmInputs()

  const viewOnly = computed(() => !plan.value || plan.value.locked || !plan.value.can_edit)
  const shown = (type: string) => !options.only || type === options.only
  // A Locked Harvest Year takes no more plans.
  const suggested = computed(() => plan.value && !plan.value.locked
    ? plan.value.suggestions.filter(s => shown(s.operation_type))
    : [])
  const operations = computed(() => (plan.value?.operations ?? []).filter(o => shown(o.operation_type)))
  const byPlot = computed(() => slotsByPlot(operations.value, suggested.value))

  // ── What cells show ─────────────────────────────────────────────────────

  function inputOf(details: OperationDetails | null | undefined) {
    const id = (details as { farm_input_id?: string | null } | null | undefined)?.farm_input_id
    return id ? (farmInputs.value ?? []).find(i => i.id === id) ?? null : null
  }

  function describe(details: OperationDetails | null | undefined) {
    const found = inputOf(details)
    return summary(details, found
      ? { farm_input: { id: found.id, name: found.name, kind: found.kind, archived: Boolean(found.archived_at) }, nutrients: null }
      : null)
  }

  /** The two lines of a cell: what kind of work, and what tells it apart. */
  function lines(op: Planned, details: OperationDetails | null | undefined): { title: string, detail: string } {
    const kind = t(`app.operationTypes.${op.operation_type}`)
    const input = inputOf(details)
    const values = details as Record<string, unknown> | null | undefined
    if (options.only === 'fertilisation') {
      const amount = typeof values?.amount === 'number' && typeof values.unit === 'string'
        ? `${decimal(values.amount)} ${t(`app.details.values.fertilisationUnit.${values.unit}`)}`
        : ''
      return { title: input?.name ?? kind, detail: amount }
    }
    if (input) return { title: kind, detail: input.name }
    const naming = TELLING_DETAIL[op.operation_type]
    const value = naming ? values?.[naming.key] : null
    return { title: kind, detail: naming && typeof value === 'string' ? t(`app.details.values.${naming.group}.${value}`) : '' }
  }

  /** A cell's plain text: the whole plan, so copying and pasting it means exactly this plan. */
  function textOf(op: Planned): string {
    return [t(`app.operationTypes.${op.operation_type}`), describe(op.planned_details), weekLabel(op.planned_week, options.year())]
      .filter(Boolean).join(' · ')
  }

  // Every text seen stays known, so a copied cell can be pasted even after it changed.
  const copied = new Map<string, CopiedPlan>()
  watch([operations, suggested, farmInputs], () => {
    for (const op of [...operations.value, ...suggested.value]) copied.set(textOf(op), copyOf(op, plan.value!.harvest_year))
  }, { immediate: true })

  function originTip(suggestion: OperationSuggestion, crop: string): string {
    const origin = suggestion.origin
    if (origin.kind === 'history') {
      return t('app.planning.operations.fromHistory', { crop, year: origin.harvest_year, plot: origin.plot })
    }
    return [t('app.planning.operations.fromBaseSequence', { crop }), ...origin.sources.map(shortSource)].join('\n')
  }

  function cellData(slot: Slot, crop: string): OperationCellData {
    const year = options.year()
    const op = slot.operation
    if (!op) {
      const details = slot.suggestion.planned_details
      return {
        ...lines(slot.suggestion, details),
        week: weekLabel(slot.suggestion.planned_week, year),
        tip: [describe(details), originTip(slot.suggestion, crop)].filter(Boolean).join('\n'),
        done: false,
        suggestion: true
      }
    }
    const details = op.done ? op.actual_details ?? op.planned_details : op.planned_details
    const when = op.done && op.performed_on
      ? t('app.planning.operations.doneOn', { date: day(op.performed_on) })
      : op.task.due_date ? t('app.planning.operations.dueOn', { date: day(op.task.due_date) }) : ''
    return {
      ...lines(op, details),
      week: weekLabel(slotWeek(slot), year),
      tip: [op.task.title, describe(details), when].filter(Boolean).join('\n'),
      done: op.done,
      suggestion: false
    }
  }

  const rows = computed<OperationRow[]>(() => {
    const actions = {
      add: t('app.planning.operations.add'),
      insert: t('app.planning.operations.insert'),
      edit: t('app.planning.operations.edit'),
      tick: t('app.planning.operations.tick'),
      untick: t('app.planning.operations.untick'),
      confirm: t('app.planning.operations.confirm')
    }
    return options.rows().map(row => ({
      ...row,
      editable: !viewOnly.value,
      actions,
      cells: (byPlot.value.get(row.id) ?? []).map(slot => cellData(slot, landUseLabel(row.plot.land_use_name)))
    }))
  })

  const columnCount = computed(() => Math.max(
    options.only ? 2 : 4,
    ...options.rows().map(row => (byPlot.value.get(row.id)?.length ?? 0) + 1)
  ))
  const indexOf = (column: string) => Number(column.slice('op-'.length))
  const slotAt = (plotId: string, index: number): Slot | undefined => byPlot.value.get(plotId)?.[index]
  const opAt = (plotId: string, index: number) => slotAt(plotId, index)?.operation
  const weekAt = (plotId: string, index: number) => {
    const slot = slotAt(plotId, index)
    return slot ? slotWeek(slot) : null
  }

  function columns<Row extends OperationRow>(title: (n: number) => string, width: number, group?: string): GridColumn<Row>[] {
    return Array.from({ length: columnCount.value }, (_, index): GridColumn<Row> => ({
      key: `op-${index}`,
      title: title(index + 1),
      width,
      group,
      picker: true,
      cell: OperationCell,
      value: (row) => {
        const slot = slotAt(row.id, index)
        return slot ? textOf(slot.operation ?? slot.suggestion) : ''
      },
      readonly: row => Boolean(opAt(row.id, index)?.done),
      // A Done Operation is not hatched: hatching means there is nothing to enter.
      hatched: () => false,
      cellKey: row => `${JSON.stringify(row.cells[index] ?? null)}|${row.cells.length === index}|${row.editable}`
    }))
  }

  // ── Applying, undoing and redoing ───────────────────────────────────────

  const history = new EditHistory<OperationEdit>()

  async function send(edits: OperationEdit[]): Promise<boolean> {
    const { data, error } = await api.POST('/api/farms/{farm_id}/harvest-years/{year}/planning/operations', {
      params: { path: { farm_id: options.farmId(), year: options.year() } },
      body: { edits }
    })
    if (data) {
      plan.value = data
      await options.changed?.()
      return true
    }
    const code = (error as { detail?: unknown } | undefined)?.detail
    const key = typeof code === 'string' ? `app.planning.errors.${code}` : ''
    toast.add({ title: key && te(key) ? t(key) : t('app.planning.errors.failed'), color: 'error', icon: 'i-lucide-circle-alert' })
    await refresh()
    return false
  }

  async function apply(changes: OperationChange[]) {
    const batch = batchOf(
      changes.map(c => ({ key: { id: c.operationId, plotId: c.plotId }, before: c.before, after: c.after })),
      key => key.id,
      sameState,
      (key, state: OperationState | null): OperationEdit => ({ operation_id: key.id, plot_id: key.plotId, state })
    )
    if (batch.edits.length && await send(batch.edits)) {
      history.record(batch)
      options.recorded?.()
    }
  }

  async function undo() {
    const edits = history.undo()
    if (edits && !await send(edits)) history.redo()
  }

  async function redo() {
    const edits = history.redo()
    if (edits && !await send(edits)) history.undo()
  }

  /** Pasting, filling and deleting in Operation cells; other columns are ignored. */
  function onChange(gridChanges: GridChange[]) {
    const { changes, unknown } = cellChanges(
      gridChanges.filter(c => c.column.startsWith('op-')).map(c => ({ plotId: c.rowId, index: indexOf(c.column), value: c.value })),
      byPlot.value,
      text => copied.get(text),
      options.year(),
      newOperationId
    )
    if (unknown) {
      toast.add({ title: t('app.planning.operations.unknown', { count: unknown }, unknown), color: 'warning', icon: 'i-lucide-circle-help' })
    }
    return apply(changes)
  }

  // ── Editing one Operation ───────────────────────────────────────────────

  const editing = ref<Editing | null>(null)
  const ticking = ref<{ operation: PlanOperation, rect: Rect, date: string } | null>(null)
  const newType = options.only ?? null

  function edit(plotId: string, index: number, rect: Rect) {
    const slot = slotAt(plotId, index)
    if (viewOnly.value || slot?.operation?.done) return
    const previous = weekAt(plotId, index - 1)
    if (!slot) {
      editing.value = { plotId, operation: null, rect, initial: { type: newType, details: null, week: weekBetween(previous, null) }, neighbours: { previous } }
      return
    }
    // A Suggestion opens filled in; saving it plans it.
    const plan = slot.operation ?? slot.suggestion
    editing.value = {
      plotId,
      operation: slot.operation ?? null,
      rect,
      initial: { type: plan.operation_type as OperationTypeCode, details: plan.planned_details, week: plan.planned_week },
      neighbours: { previous, next: weekAt(plotId, index + 1) }
    }
  }

  function insert(plotId: string, index: number, rect: Rect) {
    const previous = weekAt(plotId, index - 1)
    const next = weekAt(plotId, index)
    editing.value = { plotId, operation: null, rect, initial: { type: newType, details: null, week: weekBetween(previous, next) }, neighbours: { previous, next } }
  }

  function close() {
    editing.value = null
    ticking.value = null
  }

  function save(planned: Pick<OperationState, 'operation_type' | 'planned_details' | 'planned_week'>) {
    const current = editing.value
    if (!current) return
    const before = current.operation ? stateOf(current.operation) : null
    close()
    return apply([{
      operationId: current.operation?.operation_id ?? newOperationId(),
      plotId: current.plotId,
      before,
      after: { ...(before ?? { done: false, performed_on: null, task: null }), ...planned }
    }])
  }

  function remove() {
    const operation = editing.value?.operation
    close()
    if (operation) return apply([{ operationId: operation.operation_id, plotId: operation.plot_id, before: stateOf(operation), after: null }])
  }

  function setDone(operation: PlanOperation, done: boolean, performedOn: string | null) {
    close()
    return apply([{
      operationId: operation.operation_id,
      plotId: operation.plot_id,
      before: stateOf(operation),
      after: { ...stateOf(operation), done, performed_on: performedOn }
    }])
  }

  // ── Suggestions ─────────────────────────────────────────────────────────

  const openSuggestions = computed(() => suggested.value.filter(s => options.rows().some(row => row.id === s.plot_id)))
  // The full citations of the sources the Suggestions name.
  const sources = computed(() => openSuggestions.value.flatMap(s => s.origin.kind === 'history' ? [] : s.origin.sources))

  function confirm(list: OperationSuggestion[]) {
    return apply(list.map(s => ({ operationId: newOperationId(), plotId: s.plot_id, before: null, after: stateFromSuggestion(s) })))
  }

  function confirmCells(cells: { rowId: string, column: string }[]) {
    return confirm(cells
      .filter(c => c.column.startsWith('op-'))
      .flatMap(c => slotAt(c.rowId, indexOf(c.column))?.suggestion ?? []))
  }

  /** The buttons inside cells, which only carry `data-action` as cells render outside the app. */
  function onClick(event: MouseEvent): boolean {
    const button = (event.target as HTMLElement).closest<HTMLElement>('[data-action]')
    if (!button?.dataset.row || viewOnly.value) return false
    const { action, row: plotId = '', index: at } = button.dataset
    const index = Number(at)
    const rect = (button.closest('.rgCell') ?? button).getBoundingClientRect()
    const operation = opAt(plotId, index)
    if (action === 'add' || action === 'edit') edit(plotId, index, rect)
    else if (action === 'insert') insert(plotId, index, rect)
    else if (action === 'confirm') {
      const suggestion = slotAt(plotId, index)?.suggestion
      if (suggestion) confirm([suggestion])
    }
    else if (action === 'tick' && operation) {
      if (operation.done) setDone(operation, false, null)
      else ticking.value = { operation, rect, date: doneDateFor(operation, todayIso()) }
    }
    else return false
    return true
  }

  function onPick(pick: GridPick) {
    edit(pick.rowId, indexOf(pick.column), pick.rect)
  }

  await loading
  // One object, so that components take it as it is; refs are unwrapped.
  return reactive({
    plan,
    only: options.only,
    viewOnly,
    rows,
    columns,
    openSuggestions,
    sources,
    editing,
    ticking,
    year: computed(options.year),
    onChange,
    onClick,
    onPick,
    confirm,
    confirmCells,
    save,
    remove,
    setDone,
    close,
    undo,
    redo
  })
}

export type OperationGrid = Awaited<ReturnType<typeof useOperationGrid>>
