<script setup lang="ts">
import type { PlotFilter, PlotGroup } from '~/utils/plot-filter'
import type { PlanningMode } from '~/utils/planning'
import { baseColumns, PLANNING_MODES, planningRows } from '~/utils/planning'
import PlotCell from '~/components/app/planning/PlotCell.vue'
import CropCell from '~/components/app/planning/CropCell.vue'

definePageMeta({ layout: 'app', wide: true })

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
const filter = computed<PlotFilter>({
  get: () => {
    const group = typeof route.query.group === 'string' ? route.query.group as PlotGroup : null
    const crops = ([] as unknown[]).concat(route.query.crop ?? []).filter((c): c is string => typeof c === 'string')
    return { group, crops }
  },
  set: ({ group, crops }) => {
    router.replace({ query: { ...route.query, group: group ?? undefined, crop: crops.length ? crops : undefined } })
  }
})

const allPlots = computed(() => plots.value ?? [])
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
const readonly = computed(() => membership.value?.role === 'advisor' || locked.value)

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

    <div class="hidden space-y-4 md:block">
      <div class="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 class="text-3xl font-semibold text-highlighted">
            {{ t('app.planning.title') }}
          </h1>
          <p class="mt-1 max-w-3xl text-sm text-muted">
            {{ t('app.planning.lead') }}
          </p>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          <AppPlanningNextYearButton
            v-if="canStartNextYear && farm && year !== null"
            :farm-id="farm.id"
            :year="year"
            @created="onNextYear"
          />
          <UTabs
            v-model="mode"
            :items="modeItems"
            :content="false"
            size="sm"
            data-testid="planning-modes"
          />
        </div>
      </div>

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
        <AppPlotFilterPills
          v-if="allPlots.length"
          v-model="filter"
          :plots="allPlots"
        />

        <UAlert
          v-if="locked"
          color="neutral"
          variant="subtle"
          icon="i-lucide-lock"
          :description="t('app.planning.locked', { year })"
          data-testid="planning-locked"
        />

        <p
          class="text-sm text-muted"
          data-testid="planning-mode-lead"
        >
          {{ t(`app.planning.modes.${mode}.lead`) }}
        </p>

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
          <AppPlanningGrid
            v-else
            class="h-[calc(100vh-20rem)] min-h-96"
            :rows="rows"
            :columns="columns"
            :readonly="readonly"
          />
          <template #fallback>
            <div class="h-96 animate-pulse rounded-lg bg-elevated" />
          </template>
        </ClientOnly>
      </template>

      <div
        v-else-if="status === 'pending'"
        class="h-96 animate-pulse rounded-lg bg-elevated"
      />
    </div>
  </div>
</template>
