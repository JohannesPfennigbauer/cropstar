<script setup lang="ts">
import type { GridColumn } from '~/utils/planning-grid'
import type { PlanningRow } from '~/utils/planning'
import { chartPlots } from '~/utils/planning'
import { type OperationRow, shownWeek } from '~/utils/operations-plan'
import { areaByCrop, hectaresByWeek, operationsByType } from '~/utils/planning-charts'

// Mode 2: the Operations of the shown Plots in this Harvest Year, one column after the other by
// planned week (see `useOperationGrid`).
const props = defineProps<{
  farmId: string
  year: number
  rows: PlanningRow[]
  baseColumns: GridColumn<PlanningRow>[]
}>()

const { t } = useI18n()

const operations = await useOperationGrid({
  farmId: () => props.farmId,
  year: () => props.year,
  rows: () => props.rows
})

const columns = computed<GridColumn<OperationRow>[]>(() => [
  ...(props.baseColumns as GridColumn<OperationRow>[]),
  ...operations.columns(n => t('app.planning.operations.column', { n }), 165)
])

const grid = ref<{ focus: () => void, selectedCells: () => Promise<{ rowId: string, column: string }[]> } | null>(null)

async function confirmSelected() {
  await operations.confirmCells(await grid.value?.selectedCells() ?? [])
}

const plots = computed(() => chartPlots(props.rows))
const planned = computed(() => (operations.plan?.operations ?? [])
  .map(o => ({ plot_id: o.plot_id, operation_type: o.operation_type, week: shownWeek(o) })))
</script>

<template>
  <div @click="operations.onClick">
    <Teleport
      defer
      to="#planning-charts"
    >
      <AppPlanningCharts
        :year="year"
        :area="areaByCrop(plots)"
        :weeks="hectaresByWeek(planned, plots)"
        :third="{ kind: 'types', types: operationsByType(planned, plots) }"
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
        <p>{{ t('app.planning.modes.operations.lead') }}</p>
        <p v-if="!operations.viewOnly">
          {{ t('app.planning.operations.hint') }}
        </p>
      </AppPlanningHelpButton>
    </Teleport>
    <AppPlanningGrid
      ref="grid"
      :rows="operations.rows"
      :columns="columns"
      :row-height="34"
      :readonly="operations.viewOnly"
      @change="operations.onChange"
      @pick="operations.onPick"
      @undo="operations.undo"
      @redo="operations.redo"
    />
    <AppPlanningOperationPopovers
      :operations="operations"
      @closed="grid?.focus()"
    />
    <Teleport
      defer
      to="#planning-sources"
    >
      <AppSourceList :sources="operations.sources" />
    </Teleport>
  </div>
</template>
