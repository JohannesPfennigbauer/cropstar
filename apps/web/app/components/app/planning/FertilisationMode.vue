<script setup lang="ts">
import type { CommandPaletteGroup } from '@nuxt/ui'
import type { GridChange, GridColumn, GridGroup, GridPick } from '~/utils/planning-grid'
import type { PlanningRow } from '~/utils/planning'
import { chartPlots } from '~/utils/planning'
import type { BalancePlan, FertilisationColumn, FertilisationRow, InputColumn } from '~/utils/fertilisation-plan'
import {
  applies, choicesOf, DETAIL_GROUP, figureCells, INPUT_COLUMNS, parseInput, PLOT_GROUP, statedText, statedValue
} from '~/utils/fertilisation-plan'
import { batchOf, EditHistory } from '~/utils/planning-edits'
import { parseDecimal } from '~/utils/inline-edit'
import { shownWeek } from '~/utils/operations-plan'
import { areaByCrop, balanceByCrop, hectaresByWeek } from '~/utils/planning-charts'
import BalanceCell from '~/components/app/planning/BalanceCell.vue'

// Mode 3: the fertilisations of each Plot, the same Operations as in mode 2, what they do to the
// balance, and everything the balance needs to know about a Plot, edited like a spreadsheet.
const props = defineProps<{
  farmId: string
  year: number
  rows: PlanningRow[]
  baseColumns: GridColumn<PlanningRow>[]
  /** A Plot and column to jump to, e.g. from the field balance report. */
  openPlot?: string
  openColumn?: string
}>()

const { t, te, locale } = useI18n()
const api = useApi()
const toast = useToast()
const { decimal } = useFormat()

const { data: balance, refresh } = await useAsyncData(
  () => `planning-fertilisation-${props.farmId}-${props.year}`,
  async () => (await api.GET('/api/farms/{farm_id}/harvest-years/{year}/planning/fertilisation', {
    params: { path: { farm_id: props.farmId, year: props.year } }
  })).data ?? null,
  { watch: [() => props.year] }
)

// Undo steps back through Operations and Plot details in the order they were made.
type Source = 'operations' | 'details'
const done: Source[] = []
const undone: Source[] = []
function recorded(source: Source) {
  done.push(source)
  undone.length = 0
}

const operations = await useOperationGrid({
  farmId: () => props.farmId,
  year: () => props.year,
  rows: () => props.rows,
  only: 'fertilisation',
  changed: () => refresh(),
  recorded: () => recorded('operations')
})

const plans = computed(() => new Map((balance.value?.rows ?? []).map(row => [row.plot_id, row])))
const canEditDetails = computed(() => balance.value?.can_edit_details ?? false)
const intlLocale = computed(() => locale.value === 'en' ? 'en-GB' : 'de-AT')
const words = computed(() => ({ t, number: decimal, locale: intlLocale.value, sources: balance.value?.sources ?? [] }))
const lists = computed(() => ({ predecessorClasses: balance.value?.predecessor_classes ?? [] }))

const gridRows = computed<FertilisationRow[]>(() => operations.rows.map((row) => {
  const plan = plans.value.get(row.id) ?? null
  return { ...row, plan, figures: plan ? figureCells(plan, words.value) : {} }
}))

const WIDTHS: Record<FertilisationColumn, number> = {
  kg: 70, ackerzahl: 55, note: 160, plotStub: 22,
  applied: 100, allowed: 70, predecessor: 75, coverCrop: 110, carry: 70, yield: 75, level: 90,
  reason: 170, variant: 140, legume: 80, cap: 95, capSource: 160, detailStub: 22,
  balance: 110
}
const PICKERS: FertilisationColumn[] = ['predecessor', 'coverCrop', 'level', 'reason', 'variant', 'legume', 'capSource']
const READ_ONLY: FertilisationColumn[] = ['applied', 'allowed', 'balance', 'plotStub', 'detailStub']

const isInput = (column: string): column is InputColumn => (INPUT_COLUMNS as readonly string[]).includes(column)

function cellText(column: FertilisationColumn, row: FertilisationRow): string {
  if (isInput(column)) return statedText(column, row.plan, words.value, lists.value)
  return row.figures[column]?.text ?? ''
}

function editable(column: FertilisationColumn, row: FertilisationRow): boolean {
  if (!canEditDetails.value || !applies(column, row.plan) || READ_ONLY.includes(column)) return false
  return column !== 'yield' || Boolean(row.plan?.assumption)
}

function column(key: FertilisationColumn, title: string, extra: Partial<GridColumn<FertilisationRow>> = {}): GridColumn<FertilisationRow> {
  return {
    key,
    title,
    width: WIDTHS[key],
    align: 'right',
    cell: BalanceCell,
    picker: PICKERS.includes(key),
    readonly: row => !editable(key, row),
    // Only a cell with nothing to enter is hatched, not one the role or year locks.
    hatched: row => !READ_ONLY.includes(key) && row.plan !== null && !applies(key, row.plan),
    value: row => cellText(key, row),
    cellKey: row => JSON.stringify(row.figures[key] ?? null),
    ...extra
  }
}

const label = (key: string) => t(`app.planning.fertilisation.columns.${key}`)
const hint = (key: string) => t(`app.planning.fertilisation.hints.${key}`)

// ÖPUL 16 alone carries balances over. Without a basis the carry-over is still unknown.
const showCarry = computed(() => (balance.value?.rows ?? [])
  .some(row => !row.planned.excluded && row.planned.carry_basis !== 'not_participating'))

const folded = ref<string[]>(['plot', 'details'])

const columns = computed<GridColumn<FertilisationRow>[]>(() => {
  const balanceGroup = (key: FertilisationColumn) => column(key, label(key), { group: 'balance' })
  const plot = [
    column('plotStub', '', { group: 'plot' }),
    ...PLOT_GROUP.map(key => column(key, label(key), { group: 'plot', align: key === 'note' ? 'left' : 'right' }))
  ]
  const details = [
    ...DETAIL_GROUP.map(key => column(key, label(key), { group: 'details', align: 'left', hint: hint(key) })),
    column('detailStub', '', { group: 'details' })
  ]
  return [
    ...(props.baseColumns as GridColumn<FertilisationRow>[]),
    ...plot,
    ...operations.columns<FertilisationRow>(n => t('app.planning.fertilisation.application', { n }), 130, 'measures'),
    balanceGroup('applied'),
    balanceGroup('allowed'),
    balanceGroup('predecessor'),
    balanceGroup('coverCrop'),
    ...(showCarry.value ? [balanceGroup('carry')] : []),
    balanceGroup('yield'),
    balanceGroup('level'),
    ...details,
    column('balance', label('balance'), { pinned: 'end' })
  ]
})

// A folded group names what still waits inside it.
function groupTitle(key: string, title: string, stub: FertilisationColumn): string {
  if (!folded.value.includes(key)) return title
  const open = gridRows.value.filter(row => row.figures[stub]?.warn).length
  return open ? `${title} (${open})` : title
}

const groups = computed<GridGroup[]>(() => [
  { key: 'plot', title: groupTitle('plot', t('app.planning.fertilisation.groups.plot'), 'plotStub'), summary: 'plotStub', stub: true },
  { key: 'measures', title: t('app.planning.fertilisation.groups.measures') },
  { key: 'balance', title: t('app.planning.fertilisation.groups.balance') },
  { key: 'details', title: groupTitle('details', t('app.planning.fertilisation.groups.details'), 'detailStub'), summary: 'detailStub', stub: true }
])

// ── Editing Plot details ──────────────────────────────────────────────────

type Value = string | number | boolean | null
interface DetailKey { target: 'plot' | 'field', id: string, prop: string }
type DetailEdit = DetailKey & { value: Value }

const PROPS: Record<InputColumn | 'yield', [DetailKey['target'], string]> = {
  kg: ['field', 'kg_number'],
  ackerzahl: ['field', 'ackerzahl'],
  note: ['plot', 'fertilisation_note'],
  predecessor: ['plot', 'predecessor_class'],
  coverCrop: ['plot', 'cover_crop_credit'],
  carry: ['plot', 'starting_carry'],
  level: ['plot', 'yield_level'],
  reason: ['plot', 'yield_level_reason'],
  variant: ['plot', 'crop_variant'],
  legume: ['plot', 'legume_cap_condition'],
  cap: ['plot', 'cap_kg_n_per_ha'],
  capSource: ['plot', 'cap_source'],
  yield: ['plot', 'expected_yield_t_per_ha']
}

function fail(detail: unknown) {
  const key = typeof detail === 'string' ? `app.fertiliserReport.detailErrors.${detail}` : ''
  toast.add({ title: key && te(key) ? t(key) : t('app.inlineEdit.failed'), color: 'error', icon: 'i-lucide-circle-alert' })
}

/** Sends the edits, one request per Field or Plot; answers those that were saved. */
async function send(edits: DetailEdit[]): Promise<Set<DetailEdit>> {
  const requests = new Map<string, DetailEdit[]>()
  // Fields first: a yield level may only fit the new Ackerzahl.
  for (const edit of [...edits].sort((a, b) => a.target.localeCompare(b.target))) {
    const key = `${edit.target}|${edit.id}`
    requests.set(key, [...(requests.get(key) ?? []), edit])
  }
  const saved = new Set<DetailEdit>()
  for (const group of requests.values()) {
    const { target, id } = group[0]!
    const body = Object.fromEntries(group.map(e => [e.prop, e.value]))
    const { data, error } = target === 'field'
      ? await api.PATCH('/api/farms/{farm_id}/fields/{field_id}', { params: { path: { farm_id: props.farmId, field_id: id } }, body })
      : await api.PATCH('/api/farms/{farm_id}/plots/{plot_id}/fertilisation', { params: { path: { farm_id: props.farmId, plot_id: id } }, body: body as never })
    if (data) group.forEach(e => saved.add(e))
    else fail((error as { detail?: unknown } | undefined)?.detail)
  }
  await refresh()
  return saved
}

const history = new EditHistory<DetailEdit>()

/** The expected yield: taking the assumed value as it stands states nothing. */
function yieldValue(text: string | null, plan: BalancePlan): Value | undefined {
  const parsed = text === null ? null : parseDecimal(text)
  if (parsed !== null && Number.isNaN(parsed)) return undefined
  const a = plan.assumption
  if (!a || (parsed !== null && a.yield_basis !== 'plot' && a.yield_t_per_ha !== null && text === decimal(a.yield_t_per_ha))) return statedValue('yield', plan)
  return parsed
}

async function changeDetails(changes: GridChange[]) {
  let unknown = 0
  const found = changes.flatMap((change) => {
    const column = change.column as InputColumn | 'yield'
    const plan = plans.value.get(change.rowId)
    if (!plan || !PROPS[column]) return []
    const after = column === 'yield' ? yieldValue(change.value, plan) : parseInput(column, change.value, plan, words.value, lists.value)
    if (after === undefined) {
      unknown++
      return []
    }
    const [target, prop] = PROPS[column]
    const id = target === 'field' ? plan.planned.plot.field_id : plan.plot_id
    return [{ key: { target, id, prop }, before: statedValue(column, plan), after }]
  })
  if (unknown) {
    toast.add({ title: t('app.planning.fertilisation.unknown', { count: unknown }, unknown), color: 'warning', icon: 'i-lucide-circle-help' })
  }
  const batch = batchOf<DetailKey, Value, DetailEdit>(found, k => `${k.target}|${k.id}|${k.prop}`, (a, b) => a === b, (key, value) => ({ ...key, value }))
  if (!batch.edits.length) return
  const saved = await send(batch.edits)
  const kept = batch.edits.map((edit, i) => [edit, batch.inverse[i]!] as const).filter(([edit]) => saved.has(edit))
  if (!kept.length) return
  history.record({ edits: kept.map(([e]) => e), inverse: kept.map(([, i]) => i) })
  recorded('details')
}

async function onChange(changes: GridChange[]) {
  await changeDetails(changes.filter(c => !c.column.startsWith('op-')))
  await operations.onChange(changes)
}

async function undo() {
  const source = done.pop()
  if (!source) return
  undone.push(source)
  if (source === 'operations') return operations.undo()
  const edits = history.undo()
  if (edits) await send(edits)
}

async function redo() {
  const source = undone.pop()
  if (!source) return
  done.push(source)
  if (source === 'operations') return operations.redo()
  const edits = history.redo()
  if (edits) await send(edits)
}

// ── Choosing from a list ──────────────────────────────────────────────────

const grid = ref<{
  focus: () => void
  focusCell: (rowId: string, column: string) => Promise<void>
  selectedCells: () => Promise<{ rowId: string, column: string }[]>
} | null>(null)

const picking = ref<GridPick | null>(null)

function closePicker() {
  picking.value = null
  nextTick(() => grid.value?.focus())
}

function choose(value: string | null) {
  const pick = picking.value
  closePicker()
  if (pick) onChange([{ rowId: pick.rowId, column: pick.column, value }])
}

const EARLIER: Partial<Record<FertilisationColumn, 'yield_level_reasons' | 'cap_sources'>> = {
  reason: 'yield_level_reasons',
  capSource: 'cap_sources'
}

const pickerGroups = computed<CommandPaletteGroup[]>(() => {
  const pick = picking.value
  const plan = pick ? plans.value.get(pick.rowId) : null
  if (!pick || !plan) return []
  const column = pick.column as FertilisationColumn
  const earlier = EARLIER[column]
  const items = earlier
    ? (balance.value?.[earlier] ?? []).map(text => ({ label: text, onSelect: () => choose(text) }))
    : choicesOf(column, plan, words.value, lists.value).map(c => ({ label: c.label, suffix: c.hint, onSelect: () => choose(c.key) }))
  const clear = column === 'legume'
    ? []
    : [{ label: t('app.planning.fertilisation.clear'), icon: 'i-lucide-eraser', onSelect: () => choose(null) }]
  return [
    ...(items.length ? [{ id: 'choices', label: earlier ? t('app.planning.fertilisation.earlier') : label(column), items }] : []),
    ...(clear.length ? [{ id: 'clear', items: clear }] : [])
  ]
})

const freeText = computed(() => picking.value && EARLIER[picking.value.column as FertilisationColumn]
  ? (text: string) => ({ label: t('app.planning.fertilisation.useText', { text }), icon: 'i-lucide-pencil', onSelect: () => choose(text) })
  : undefined)

function onPick(pick: GridPick) {
  if (pick.column.startsWith('op-')) operations.onPick(pick)
  else picking.value = pick
}

async function confirmSelected() {
  await operations.confirmCells(await grid.value?.selectedCells() ?? [])
}

// A link from the report lands on the missing cell of its Plot.
onMounted(() => {
  const plotId = props.openPlot
  if (!plotId) return
  const row = gridRows.value.find(r => r.id === plotId)
  const target = (props.openColumn as FertilisationColumn | undefined)
    ?? INPUT_COLUMNS.find(c => row?.figures[c]?.warn)
    ?? 'yield'
  if (DETAIL_GROUP.includes(target as InputColumn)) folded.value = folded.value.filter(g => g !== 'details')
  if (PLOT_GROUP.includes(target as InputColumn)) folded.value = folded.value.filter(g => g !== 'plot')
  // The grid draws its rows a moment after it is mounted.
  setTimeout(() => grid.value?.focusCell(plotId, target), 300)
})

const plots = computed(() => chartPlots(props.rows))
const planned = computed(() => (operations.plan?.operations ?? [])
  .map(o => ({ plot_id: o.plot_id, operation_type: o.operation_type, week: shownWeek(o) })))
const balances = computed(() => new Map((balance.value?.rows ?? []).map(row => [row.plot_id, {
  recorded: row.recorded.balance_per_ha.value,
  planned: row.planned.balance_per_ha.value
}])))
</script>

<template>
  <div @click="operations.onClick($event)">
    <Teleport
      defer
      to="#planning-charts"
    >
      <AppPlanningCharts
        :year="year"
        :area="areaByCrop(plots)"
        :weeks="hectaresByWeek(planned, plots)"
        :third="{ kind: 'balance', balances: balanceByCrop(plots, balances) }"
      />
    </Teleport>
    <Teleport
      defer
      to="#planning-actions"
    >
      <AppPlanningSuggestionBar
        v-if="!operations.viewOnly && operations.openSuggestions.length"
        testid="operation-suggestions"
        :count="operations.openSuggestions.length"
        @selected="confirmSelected"
        @all="operations.confirm(operations.openSuggestions)"
      />
      <AppPlanningHelpButton>
        <p>{{ t('app.planning.modes.fertilisation.lead') }}</p>
        <p>{{ t('app.planning.fertilisation.hint') }}</p>
      </AppPlanningHelpButton>
    </Teleport>
    <AppPlanningGrid
      ref="grid"
      v-model:folded="folded"
      :rows="gridRows"
      :columns="columns"
      :groups="groups"
      :row-height="34"
      :readonly="operations.viewOnly && !canEditDetails"
      @change="onChange"
      @pick="onPick"
      @undo="undo"
      @redo="redo"
    />
    <AppPlanningOperationPopovers
      :operations="operations"
      @closed="grid?.focus()"
    />
    <Teleport
      defer
      to="#planning-sources"
    >
      <AppSourceList :sources="[...(balance?.sources ?? []), ...operations.sources]" />
    </Teleport>
    <AppPlanningGridPicker
      v-if="picking"
      :pick="picking"
      :groups="pickerGroups"
      :free-text="freeText"
      :limit="100"
      :placeholder="label(picking.column)"
      @close="closePicker"
    />
  </div>
</template>
