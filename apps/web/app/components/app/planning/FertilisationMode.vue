<script setup lang="ts">
import type { GridChange, GridColumn, GridGroup, GridPick } from '~/utils/planning-grid'
import type { PlanningRow } from '~/utils/planning'
import { chartPlots } from '~/utils/planning'
import type { FertilisationRow } from '~/utils/fertilisation-plan'
import { figureCells } from '~/utils/fertilisation-plan'
import { parseDecimal } from '~/utils/inline-edit'
import { shownWeek } from '~/utils/operations-plan'
import { areaByCrop, balanceByCrop, hectaresByWeek } from '~/utils/planning-charts'
import BalanceCell from '~/components/app/planning/BalanceCell.vue'

// Mode 3: the fertilisations of each Plot, the same Operations as in mode 2, and what they do to
// the balance. Plot details the balance needs are folded away beside it.
const props = defineProps<{
  farmId: string
  year: number
  rows: PlanningRow[]
  baseColumns: GridColumn<PlanningRow>[]
  /** A Plot to open the details of, e.g. from the field balance report. */
  openPlot?: string
}>()

const { t, locale } = useI18n()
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

const operations = await useOperationGrid({
  farmId: () => props.farmId,
  year: () => props.year,
  rows: () => props.rows,
  only: 'fertilisation',
  changed: () => refresh()
})

const plans = computed(() => new Map((balance.value?.rows ?? []).map(row => [row.plot_id, row])))
const canEditDetails = computed(() => balance.value?.can_edit_details ?? false)
const intlLocale = computed(() => locale.value === 'en' ? 'en-GB' : 'de-AT')

const gridRows = computed<FertilisationRow[]>(() => operations.rows.map((row) => {
  const plan = plans.value.get(row.id)
  return {
    ...row,
    editableDetails: canEditDetails.value,
    figures: plan ? figureCells(plan, { t, number: decimal, locale: intlLocale.value, sources: balance.value!.sources }) : {}
  }
}))

function figureColumn(key: string, title: string, width: number, extra: Partial<GridColumn<FertilisationRow>> = {}): GridColumn<FertilisationRow> {
  return {
    key,
    title,
    width,
    align: 'right',
    cell: BalanceCell,
    readonly: true,
    value: row => row.figures[key]?.text ?? '',
    cellKey: row => `${JSON.stringify(row.figures[key] ?? null)}|${row.editableDetails}`,
    ...extra
  }
}

// Detail cells open the form for the Plot, by click or keyboard.
const detailColumn = (key: string, title: string, width: number) => figureColumn(key, title, width, {
  group: 'details',
  picker: true,
  readonly: row => !row.editableDetails
})

const columns = computed<GridColumn<FertilisationRow>[]>(() => [
  ...(props.baseColumns as GridColumn<FertilisationRow>[]),
  ...operations.columns<FertilisationRow>(n => t('app.planning.fertilisation.application', { n }), 130),
  figureColumn('yield', t('app.planning.fertilisation.columns.yield'), 105, {
    readonly: row => !row.editableDetails || !plans.value.get(row.id)?.assumption
  }),
  figureColumn('applied', t('app.planning.fertilisation.columns.applied'), 65, { group: 'n' }),
  figureColumn('appliedPlanned', t('app.planning.fertilisation.columns.appliedPlanned'), 90, { group: 'n' }),
  figureColumn('balance', t('app.planning.fertilisation.columns.balance'), 75, { group: 'n' }),
  figureColumn('balancePlanned', t('app.planning.fertilisation.columns.balancePlanned'), 125, { group: 'n' }),
  figureColumn('difference', t('app.planning.fertilisation.columns.difference'), 55, { group: 'n' }),
  detailColumn('details', t('app.planning.fertilisation.columns.details'), 95),
  detailColumn('level', t('app.fertiliserReport.columns.level'), 100),
  detailColumn('credit', t('app.fertiliserReport.columns.credit'), 90),
  detailColumn('cap', t('app.fertiliserReport.columns.cap'), 100),
  detailColumn('carry', t('app.fertiliserReport.columns.carry'), 90),
  detailColumn('kg', t('app.fertiliserReport.columns.kg'), 70),
  detailColumn('ackerzahl', t('app.fertiliserReport.columns.ackerzahl'), 60)
])

const groups = computed<GridGroup[]>(() => [
  { key: 'n', title: t('app.planning.fertilisation.groups.n'), summary: 'balancePlanned' },
  { key: 'details', title: t('app.planning.fertilisation.groups.details'), summary: 'details' }
])
const folded = ref<string[]>(['details'])

// ── Editing ───────────────────────────────────────────────────────────────

async function saveExpectedYield(plotId: string, value: string | null) {
  const plan = plans.value.get(plotId)
  if (!plan?.assumption) return
  const parsed = value === null ? null : parseDecimal(value)
  if (parsed !== null && Number.isNaN(parsed)) {
    toast.add({ title: t('app.fertiliserReport.detailErrors.invalid_number'), color: 'error', icon: 'i-lucide-circle-alert' })
    return
  }
  // Confirming the assumed value as it stands states nothing new.
  const stated = plan.planned.details.expected_yield_t_per_ha
  if (parsed === (stated === null || stated === undefined ? null : Number(stated))) return
  if (parsed !== null && plan.assumption.yield_basis !== 'plot' && value === decimal(plan.assumption.yield_t_per_ha ?? 0)) return
  const { data } = await api.PATCH('/api/farms/{farm_id}/plots/{plot_id}/fertilisation', {
    params: { path: { farm_id: props.farmId, plot_id: plotId } },
    body: { expected_yield_t_per_ha: parsed } as never
  })
  if (!data) toast.add({ title: t('app.inlineEdit.failed'), color: 'error', icon: 'i-lucide-circle-alert' })
  await refresh()
}

async function onChange(changes: GridChange[]) {
  for (const change of changes.filter(c => c.column === 'yield')) {
    await saveExpectedYield(change.rowId, change.value)
  }
  await operations.onChange(changes)
}

const detailsAt = ref<{ plotId: string, rect: { left: number, top: number, bottom: number } } | null>(null)

function openDetails(plotId: string, rect: { left: number, top: number, bottom: number }) {
  if (canEditDetails.value && plans.value.has(plotId)) detailsAt.value = { plotId, rect }
}

function onPick(pick: GridPick) {
  if (pick.column.startsWith('op-')) operations.onPick(pick)
  else openDetails(pick.rowId, pick.rect)
}

function onClick(event: MouseEvent) {
  if (operations.onClick(event)) return
  // The whole cell opens the details, not only its text.
  const cell = (event.target as HTMLElement).closest<HTMLElement>('.rgCell')
  const target = cell?.querySelector<HTMLElement>('[data-action="details"]')
  if (cell && target?.dataset.row) openDetails(target.dataset.row, cell.getBoundingClientRect())
}

const grid = ref<{ focus: () => void, selectedCells: () => Promise<{ rowId: string, column: string }[]> } | null>(null)

async function confirmSelected() {
  await operations.confirmCells(await grid.value?.selectedCells() ?? [])
}

function closeDetails() {
  detailsAt.value = null
  nextTick(() => grid.value?.focus())
}

async function onDetailsSaved() {
  await refresh()
  closeDetails()
}

const plots = computed(() => chartPlots(props.rows))
const planned = computed(() => (operations.plan?.operations ?? [])
  .map(o => ({ plot_id: o.plot_id, operation_type: o.operation_type, week: shownWeek(o) })))
const balances = computed(() => new Map((balance.value?.rows ?? []).map(row => [row.plot_id, {
  recorded: row.recorded.balance_per_ha.value,
  planned: row.planned.balance_per_ha.value
}])))

onMounted(() => {
  if (props.openPlot) openDetails(props.openPlot, { left: window.innerWidth / 2 - 200, top: 160, bottom: 160 })
})
</script>

<template>
  <div @click="onClick">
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
      @undo="operations.undo"
      @redo="operations.redo"
    />
    <AppPlanningOperationPopovers
      :operations="operations"
      @closed="grid?.focus()"
    />
    <AppPlanningCellPopover
      v-if="detailsAt && plans.get(detailsAt.plotId)"
      :rect="detailsAt.rect"
      :width="420"
      @close="closeDetails"
    >
      <AppPlanningPlotDetailsForm
        :key="detailsAt.plotId"
        :farm-id="farmId"
        :plan="plans.get(detailsAt.plotId)!"
        :predecessor-classes="balance?.predecessor_classes ?? []"
        @saved="onDetailsSaved"
      />
    </AppPlanningCellPopover>
  </div>
</template>
