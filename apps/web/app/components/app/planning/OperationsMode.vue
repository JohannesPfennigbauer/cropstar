<script setup lang="ts">
import { batchOf, EditHistory } from '~/utils/planning-edits'
import type { GridChange, GridColumn, GridPick } from '~/utils/planning-grid'
import type { PlanningRow } from '~/utils/planning'
import type { OperationChange, OperationEdit, OperationRow, OperationState, OperationSuggestion, PlanOperation, CopiedPlan, Slot } from '~/utils/operations-plan'
import {
  cellChanges, copyOf, doneDateFor, newOperationId, sameState, slotsByPlot, slotWeek, stateFromSuggestion, stateOf, weekBetween, weekLabel
} from '~/utils/operations-plan'
import type { OperationDetails, OperationTypeCode } from '~/utils/operation-details'
import { TELLING_DETAIL } from '~/utils/operation-details'
import OperationCell from '~/components/app/planning/OperationCell.vue'

// Mode 2: the Operations of the shown Plots in this Harvest Year, one column after the other by
// planned week. Equal ones share a Task (the API bundles them); ticking records them as done.
// Suggestions stand between them until taken (ADR 0005: habit, never quality).
const props = defineProps<{
  farmId: string
  year: number
  rows: PlanningRow[]
  baseColumns: GridColumn<PlanningRow>[]
}>()

const { t, te } = useI18n()
const api = useApi()
const toast = useToast()
const { day } = useFormat()
const { summary } = useOperationDetails()

const { data: plan, refresh } = await useAsyncData(
  () => `planning-operations-${props.farmId}-${props.year}`,
  async () => (await api.GET('/api/farms/{farm_id}/harvest-years/{year}/planning/operations', {
    params: { path: { farm_id: props.farmId, year: props.year } }
  })).data ?? null,
  { watch: [() => props.year] }
)
const { data: farmInputs } = useFarmInputs()

const viewOnly = computed(() => !plan.value || plan.value.locked || !plan.value.can_edit)
// A Locked Harvest Year takes no more plans.
const suggested = computed(() => plan.value && !plan.value.locked ? plan.value.suggestions : [])
const byPlot = computed(() => slotsByPlot(plan.value?.operations ?? [], suggested.value))

// ── What cells show ───────────────────────────────────────────────────────

function appliedOf(details: OperationDetails | null | undefined) {
  const id = (details as { farm_input_id?: string | null } | null | undefined)?.farm_input_id
  const found = id ? (farmInputs.value ?? []).find(i => i.id === id) : null
  return found ? { farm_input: { id: found.id, name: found.name, kind: found.kind, archived: Boolean(found.archived_at) }, nutrients: null } : null
}

type Planned = Pick<PlanOperation, 'operation_type' | 'planned_details' | 'planned_week'>

function describe(details: OperationDetails | null | undefined) {
  return summary(details, appliedOf(details))
}

function tellingOf(op: Planned, details: OperationDetails | null | undefined): string {
  const applied = appliedOf(details)
  if (applied) return applied.farm_input.name
  const naming = TELLING_DETAIL[op.operation_type]
  const value = naming ? (details as Record<string, unknown> | null | undefined)?.[naming.key] : null
  return naming && typeof value === 'string' ? t(`app.details.values.${naming.group}.${value}`) : ''
}

/** A cell's plain text: the whole plan, so copying and pasting it means exactly this plan. */
function textOf(op: Planned): string {
  return [t(`app.operationTypes.${op.operation_type}`), describe(op.planned_details), weekLabel(op.planned_week, props.year)]
    .filter(Boolean).join(' · ')
}

// Every text seen stays known, so a copied cell can be pasted even after it changed.
const copied = new Map<string, CopiedPlan>()
watch([plan, farmInputs], () => {
  for (const op of [...plan.value?.operations ?? [], ...suggested.value]) copied.set(textOf(op), copyOf(op, plan.value!.harvest_year))
}, { immediate: true })

function originTip(suggestion: OperationSuggestion, crop: string): string {
  const origin = suggestion.origin
  if (origin.kind === 'history') {
    return t('app.planning.operations.fromHistory', { crop, year: origin.harvest_year, plot: origin.plot })
  }
  return [t('app.planning.operations.fromBaseSequence', { crop }), ...origin.sources.map(s => [s.citation, s.ref].filter(Boolean).join(', '))].join('\n')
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
  return props.rows.map(row => ({
    ...row,
    editable: !viewOnly.value,
    actions,
    cells: (byPlot.value.get(row.id) ?? []).map((slot) => {
      const op = slot.operation
      if (!op) {
        const details = slot.suggestion.planned_details
        return {
          title: t(`app.operationTypes.${slot.suggestion.operation_type}`),
          detail: tellingOf(slot.suggestion, details),
          week: weekLabel(slot.suggestion.planned_week, props.year),
          tip: [describe(details), originTip(slot.suggestion, landUseLabel(row.plot.land_use_name))].filter(Boolean).join('\n'),
          done: false,
          suggestion: true
        }
      }
      const details = op.done ? op.actual_details ?? op.planned_details : op.planned_details
      const when = op.done && op.performed_on
        ? t('app.planning.operations.doneOn', { date: day(op.performed_on) })
        : op.task.due_date ? t('app.planning.operations.dueOn', { date: day(op.task.due_date) }) : ''
      return {
        title: t(`app.operationTypes.${op.operation_type}`),
        detail: tellingOf(op, details),
        week: weekLabel(slotWeek(slot), props.year),
        tip: [op.task.title, describe(details), when].filter(Boolean).join('\n'),
        done: op.done,
        suggestion: false
      }
    })
  }))
})

const columnCount = computed(() => Math.max(4, ...props.rows.map(row => (byPlot.value.get(row.id)?.length ?? 0) + 1)))
const indexOf = (column: string) => Number(column.slice('op-'.length))
const slotAt = (plotId: string, index: number): Slot | undefined => byPlot.value.get(plotId)?.[index]
const opAt = (plotId: string, index: number) => slotAt(plotId, index)?.operation
const weekAt = (plotId: string, index: number) => {
  const slot = slotAt(plotId, index)
  return slot ? slotWeek(slot) : null
}

const columns = computed<GridColumn<OperationRow>[]>(() => [
  ...(props.baseColumns as GridColumn<OperationRow>[]),
  ...Array.from({ length: columnCount.value }, (_, index): GridColumn<OperationRow> => ({
    key: `op-${index}`,
    title: t('app.planning.operations.column', { n: index + 1 }),
    width: 195,
    picker: true,
    cell: OperationCell,
    value: (row) => {
      const slot = slotAt(row.id, index)
      return slot ? textOf(slot.operation ?? slot.suggestion) : ''
    },
    readonly: row => Boolean(opAt(row.id, index)?.done),
    cellKey: row => `${JSON.stringify(row.cells[index] ?? null)}|${row.cells.length === index}|${row.editable}`
  }))
])

// ── Applying, undoing and redoing ─────────────────────────────────────────

const history = new EditHistory<OperationEdit>()
const grid = ref<{ focus: () => void, selectedCells: () => Promise<{ rowId: string, column: string }[]> } | null>(null)

async function send(edits: OperationEdit[]): Promise<boolean> {
  const { data, error } = await api.POST('/api/farms/{farm_id}/harvest-years/{year}/planning/operations', {
    params: { path: { farm_id: props.farmId, year: props.year } },
    body: { edits }
  })
  if (data) {
    plan.value = data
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
  if (batch.edits.length && await send(batch.edits)) history.record(batch)
}

async function undo() {
  const edits = history.undo()
  if (edits && !await send(edits)) history.redo()
}

async function redo() {
  const edits = history.redo()
  if (edits && !await send(edits)) history.undo()
}

function onChange(gridChanges: GridChange[]) {
  const { changes, unknown } = cellChanges(
    gridChanges.filter(c => c.column.startsWith('op-')).map(c => ({ plotId: c.rowId, index: indexOf(c.column), value: c.value })),
    byPlot.value,
    text => copied.get(text),
    props.year,
    newOperationId
  )
  if (unknown) {
    toast.add({ title: t('app.planning.operations.unknown', { count: unknown }, unknown), color: 'warning', icon: 'i-lucide-circle-help' })
  }
  apply(changes)
}

// ── Editing one Operation ─────────────────────────────────────────────────

type Rect = { left: number, top: number, bottom: number }

interface Editing {
  plotId: string
  operation: PlanOperation | null
  rect: Rect
  initial: { type: OperationTypeCode | null, details: OperationDetails | null, week: string | null }
  neighbours: { previous?: string | null, next?: string | null }
}

const editing = ref<Editing | null>(null)
const ticking = ref<{ operation: PlanOperation, rect: Rect, date: string } | null>(null)

function edit(plotId: string, index: number, rect: Rect) {
  const slot = slotAt(plotId, index)
  if (viewOnly.value || slot?.operation?.done) return
  const previous = weekAt(plotId, index - 1)
  if (!slot) {
    editing.value = { plotId, operation: null, rect, initial: { type: null, details: null, week: weekBetween(previous, null) }, neighbours: { previous } }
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
  editing.value = { plotId, operation: null, rect, initial: { type: null, details: null, week: weekBetween(previous, next) }, neighbours: { previous, next } }
}

// ── Confirming Suggestions ────────────────────────────────────────────────

const openSuggestions = computed(() => suggested.value.filter(s => props.rows.some(row => row.id === s.plot_id)))

function confirm(list: OperationSuggestion[]) {
  return apply(list.map(s => ({ operationId: newOperationId(), plotId: s.plot_id, before: null, after: stateFromSuggestion(s) })))
}

async function confirmSelected() {
  const selected = await grid.value?.selectedCells() ?? []
  await confirm(selected
    .filter(c => c.column.startsWith('op-'))
    .flatMap(c => slotAt(c.rowId, indexOf(c.column))?.suggestion ?? []))
}

function close() {
  editing.value = null
  ticking.value = null
  nextTick(() => grid.value?.focus())
}

function save(planned: Pick<OperationState, 'operation_type' | 'planned_details' | 'planned_week'>) {
  const current = editing.value
  if (!current) return
  const before = current.operation ? stateOf(current.operation) : null
  close()
  apply([{
    operationId: current.operation?.operation_id ?? newOperationId(),
    plotId: current.plotId,
    before,
    after: { ...(before ?? { done: false, performed_on: null, task: null }), ...planned }
  }])
}

function remove() {
  const operation = editing.value?.operation
  close()
  if (operation) apply([{ operationId: operation.operation_id, plotId: operation.plot_id, before: stateOf(operation), after: null }])
}

function setDone(operation: PlanOperation, done: boolean, performedOn: string | null) {
  close()
  apply([{
    operationId: operation.operation_id,
    plotId: operation.plot_id,
    before: stateOf(operation),
    after: { ...stateOf(operation), done, performed_on: performedOn }
  }])
}

function onClick(event: MouseEvent) {
  const button = (event.target as HTMLElement).closest<HTMLElement>('[data-action]')
  if (!button?.dataset.row || viewOnly.value) return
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
}

function onPick(pick: GridPick) {
  edit(pick.rowId, indexOf(pick.column), pick.rect)
}
</script>

<template>
  <div
    class="space-y-3"
    @click="onClick"
  >
    <div
      v-if="!viewOnly && openSuggestions.length"
      class="flex flex-wrap items-center gap-2 text-sm"
      data-testid="operation-suggestions"
    >
      <span class="text-muted">{{ t('app.planning.operations.suggestionsLead', { count: openSuggestions.length }, openSuggestions.length) }}</span>
      <UButton
        size="xs"
        color="neutral"
        variant="outline"
        icon="i-lucide-check"
        :label="t('app.planning.rotation.confirmSelected')"
        data-testid="confirm-selected"
        @click="confirmSelected"
      />
      <UButton
        size="xs"
        color="neutral"
        variant="outline"
        icon="i-lucide-check-check"
        :label="t('app.planning.rotation.confirmAll')"
        data-testid="confirm-all"
        @click="confirm(openSuggestions)"
      />
    </div>
    <p
      v-if="!viewOnly"
      class="text-sm text-muted"
    >
      {{ t('app.planning.operations.hint') }}
    </p>
    <AppPlanningGrid
      ref="grid"
      class="h-[calc(100vh-22rem)] min-h-96"
      :rows="rows"
      :columns="columns"
      :row-height="44"
      :readonly="viewOnly"
      @change="onChange"
      @pick="onPick"
      @undo="undo"
      @redo="redo"
    />
    <AppPlanningCellPopover
      v-if="editing"
      :rect="editing.rect"
      :width="380"
      @close="close"
    >
      <AppPlanningOperationEditor
        :harvest-year="year"
        :initial="editing.initial"
        :neighbours="editing.neighbours"
        :existing="Boolean(editing.operation)"
        @save="save"
        @remove="remove"
      />
    </AppPlanningCellPopover>
    <AppPlanningCellPopover
      v-if="ticking"
      :rect="ticking.rect"
      :width="240"
      @close="close"
    >
      <form
        class="flex items-end gap-2"
        data-testid="tick-popover"
        @submit.prevent="setDone(ticking.operation, true, ticking.date || null)"
      >
        <UFormField
          :label="t('app.planning.operations.doneDate')"
          size="sm"
          class="min-w-0 flex-1"
        >
          <UInput
            v-model="ticking.date"
            type="date"
            autofocus
            data-testid="tick-date"
          />
        </UFormField>
        <UButton
          type="submit"
          size="sm"
          icon="i-lucide-check"
          :label="t('app.planning.operations.done')"
          data-testid="tick-confirm"
        />
      </form>
    </AppPlanningCellPopover>
  </div>
</template>
