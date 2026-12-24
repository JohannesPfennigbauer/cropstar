<script setup lang="ts">
import type { PlotFilter, PlotGroup } from '~/utils/plot-filter'
import type { PlanningMode } from '~/utils/planning'
import { baseColumns, PLANNING_MODES, planningRows } from '~/utils/planning'
import PlotCell from '~/components/app/planning/PlotCell.vue'
import CropCell from '~/components/app/planning/CropCell.vue'

definePageMeta({ layout: 'app', wide: true, dense: true })

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const api = useApi()
const { farm, membership } = useAuth()
const { decimal } = useFormat()
const { selected: year, years, lockOf, load: loadHarvestYears } = useHarvestYear()

useSeoMeta({ title: () => t('app.planning.title') })

const { data: plots, status } = await useAsyncData('planning-plots', async () => {
  if (!farm.value || year.value === null) return null
  const { data } = await api.GET('/api/farms/{farm_id}/plots', {
    params: { path: { farm_id: farm.value.id }, query: { harvest_year: year.value } }
  })
  return data?.features.map(feature => feature.properties) ?? null
}, { watch: [() => farm.value?.id, year] })

// Mode and filter live in the address, so a view survives a reload and can be linked to.
const mode = computed<PlanningMode>({
  get: () => PLANNING_MODES.find(m => m === route.query.mode) ?? 'rotation',
  set: value => router.replace({ query: { ...route.query, mode: value } })
})
const allPlots = computed(() => plots.value ?? [])

// Without a choice, the active Plots are shown; `group=all` is every Plot.
const filter = computed<PlotFilter>({
  get: (): PlotFilter => {
    const crops = ([] as unknown[]).concat(route.query.crop ?? []).filter((c): c is string => typeof c === 'string')
    if (typeof route.query.group === 'string') {
      return { group: route.query.group === 'all' ? null : route.query.group as PlotGroup, crops }
    }
    // A link to a Plot or a crop must show it, also when it is fallow.
    const wanted = route.query.plot || crops.length
    const active = allPlots.value.some(plot => matchesFilter(plot, { group: 'active', crops: [] }))
    return { group: wanted || !active ? null : 'active' as PlotGroup, crops }
  },
  set: ({ group, crops }) => {
    router.replace({ query: { ...route.query, group: group ?? 'all', crop: crops.length ? crops : undefined } })
  }
})

const rows = computed(() => planningRows(allPlots.value.filter(plot => matchesFilter(plot, filter.value))))

const columns = computed(() => baseColumns(
  { plot: t('app.planning.columns.plot'), crop: t('app.planning.columns.crop'), area: t('app.planning.columns.area') },
  value => decimal(value),
  PlotCell,
  CropCell
))

const locked = computed(() => lockOf(year.value) !== null)
// The next Harvest Year can be started from the latest one, by Admins.
const canStartNextYear = computed(() => membership.value?.role === 'admin'
  && year.value !== null && !years.value.includes(year.value + 1) && (plots.value?.length ?? 0) > 0)

async function onNextYear(created: number) {
  await loadHarvestYears()
  year.value = created
}

const modeItems = computed(() => PLANNING_MODES.map(value => ({
  label: t(`app.planning.modes.${value}.label`),
  value,
  icon: { rotation: 'i-lucide-refresh-cw', operations: 'i-lucide-calendar-range', fertilisation: 'i-lucide-sprout' }[value]
})))
</script>

<template>
  <div class="space-y-4">
    <UAlert
      class="md:hidden"
      color="neutral"
      variant="subtle"
      icon="i-lucide-monitor"
      :description="t('app.planning.desktopOnly')"
      data-testid="planning-desktop-only"
    />

    <div class="hidden md:block">
      <h1 class="sr-only">
        {{ t('app.planning.title') }}
      </h1>

      <UAlert
        v-if="!farm"
        color="neutral"
        variant="subtle"
        icon="i-lucide-tractor"
        :description="t('app.planning.noFarm')"
      />
      <UAlert
        v-else-if="year === null"
        color="neutral"
        variant="subtle"
        icon="i-lucide-wheat"
        :description="t('app.planning.noYear')"
      />

      <template v-else-if="plots">
        <!-- The mode fills the charts and the actions, as it loads their figures. -->
        <div
          id="planning-charts"
          class="grid min-h-56 grid-cols-3 gap-6"
          data-testid="planning-charts"
        />
        <hr class="my-2 border-default/60">
        <div class="mb-1.5 flex items-start gap-4">
          <div class="w-[70%] min-w-0">
            <AppPlotFilterPills
              v-if="allPlots.length"
              v-model="filter"
              :plots="allPlots"
            />
          </div>
          <div class="flex w-[30%] flex-wrap items-center justify-end gap-1.5">
            <UBadge
              v-if="locked"
              color="neutral"
              variant="subtle"
              icon="i-lucide-lock"
              :label="t('app.planning.lockedShort', { year })"
              :title="t('app.planning.locked', { year })"
              data-testid="planning-locked"
            />
            <UTabs
              v-model="mode"
              :items="modeItems"
              :content="false"
              size="xs"
              data-testid="planning-modes"
            />
            <AppPlanningNextYearButton
              v-if="canStartNextYear && farm && year !== null"
              :farm-id="farm.id"
              :year="year"
              @created="onNextYear"
            />
            <div
              id="planning-actions"
              class="contents"
            />
          </div>
        </div>

        <ClientOnly>
          <AppPlanningRotationMode
            v-if="mode === 'rotation'"
            :farm-id="farm.id"
            :year="year"
            :rows="rows"
            :base-columns="columns"
          />
          <AppPlanningOperationsMode
            v-else-if="mode === 'operations'"
            :farm-id="farm.id"
            :year="year"
            :rows="rows"
            :base-columns="columns"
          />
          <AppPlanningFertilisationMode
            v-else
            :farm-id="farm.id"
            :year="year"
            :rows="rows"
            :base-columns="columns"
            :open-plot="typeof route.query.plot === 'string' ? route.query.plot : undefined"
            :open-column="typeof route.query.column === 'string' ? route.query.column : undefined"
          />
          <template #fallback>
            <div class="h-96 animate-pulse rounded-lg bg-elevated" />
          </template>
        </ClientOnly>
        <!-- The sources the tooltips name, filled by the mode. -->
        <div id="planning-sources" />
      </template>

      <div
        v-else-if="status === 'pending'"
        class="h-96 animate-pulse rounded-lg bg-elevated"
      />
    </div>
  </div>
</template>
