<script setup lang="ts">
import type { PlotFilter, PlotGroup } from '~/utils/plot-filter'

// Wide: on large screens the map takes the extra width, the list keeps its own.
definePageMeta({ layout: 'app', wide: true })

const { t } = useI18n()
const api = useApi()
const route = useRoute()
const router = useRouter()
const { farm, membership } = useAuth()
const { selected: harvestYear, years, load: loadHarvestYears } = useHarvestYear()
const { hectares, moment } = useFormat()

const isAdmin = computed(() => membership.value?.role === 'admin')
const creating = ref(false)
const uploadOpen = ref(false)

useSeoMeta({ title: () => t('app.nav.home') })

async function onUploaded(year: number) {
  await loadHarvestYears()
  // A re-upload into the shown year changes its areas without changing the year.
  if (harvestYear.value === year) await refresh()
  else harvestYear.value = year
}

const { data, status, refresh } = await useAsyncData('overview-areas', async () => {
  if (!farm.value || harvestYear.value === null) return null
  const path = { farm_id: farm.value.id }
  const query = { harvest_year: harvestYear.value }
  const [plots, fields] = await Promise.all([
    api.GET('/api/farms/{farm_id}/plots', { params: { path, query } }),
    api.GET('/api/farms/{farm_id}/fields', { params: { path, query } })
  ])
  if (!plots.data || !fields.data) throw createError({ statusCode: 500 })
  return { plots: plots.data, fields: fields.data }
}, { watch: [harvestYear, () => farm.value?.id] })

const { data: members } = await useAsyncData('members', async () => {
  if (!farm.value) return []
  return (await api.GET('/api/farms/{farm_id}/members', { params: { path: { farm_id: farm.value.id } } })).data ?? []
}, { watch: [() => farm.value?.id] })

// The open Plot lives in the address, so it survives a reload and can be linked to.
const selected = computed(() => {
  const id = typeof route.query.plot === 'string' ? route.query.plot : null
  return id && data.value?.plots.features.some(f => f.id === id) ? id : null
})

function select(id: string | null) {
  const query = { ...route.query }
  if (id === null || id === selected.value) delete query.plot
  else query.plot = id
  router.replace({ query })
}

const hovered = ref<string | null>(null)

// ── Several Plots at once: Ctrl+click (or multi-select mode) in the list or on the map ──
// One click marks a single Plot and opens it; picking several closes it and offers a shared Task.
const picked = ref<string[]>([])
const multiMode = ref(false)
const pickedPlots = computed(() => (data.value?.plots.features ?? []).filter(f => picked.value.includes(f.id)))
const pickedArea = computed(() => pickedPlots.value.reduce((sum, f) => sum + f.properties.declared_area_ha, 0))
const taskOpen = ref(false)
// Bumped when a Task was created for picked Plots, so an open Plot panel shows it.
const panelVersion = ref(0)
function onPickedTaskCreated() {
  clearPicked()
  panelVersion.value++
}

function setPicked(ids: string[]) {
  picked.value = ids
  // The open Plot joins the picks; a panel for one of several would mislead.
  if (selected.value) select(null)
}

function pick(id: string) {
  const current = picked.value.length ? picked.value : selected.value ? [selected.value] : []
  setPicked(current.includes(id) ? current.filter(p => p !== id) : [...current, id])
}

/** All of a Field's shown Plots, or none when they are all picked already. */
function pickField(plotIds: string[]) {
  const current = picked.value.length ? picked.value : selected.value ? [selected.value] : []
  const all = plotIds.every(id => current.includes(id))
  setPicked(all ? current.filter(id => !plotIds.includes(id)) : [...new Set([...current, ...plotIds])])
}

const isMulti = (event: MouseEvent) => multiMode.value || event.ctrlKey || event.metaKey

function onPlotClick(event: MouseEvent, id: string) {
  if (isMulti(event)) return pick(id)
  picked.value = []
  select(id)
}

function onFieldClick(event: MouseEvent, plotIds: string[]) {
  if (isMulti(event)) pickField(plotIds)
}

function onMapPlot(id: string) {
  if (multiMode.value) return pick(id)
  picked.value = []
  select(id)
}

function clearPicked() {
  picked.value = []
  multiMode.value = false
}

// Picks belong to one Harvest Year.
watch(harvestYear, () => {
  picked.value = []
})

// One line for the year: imported areas may mix borrowed geometry and none at all.
const provenance = computed(() => {
  const features = data.value?.plots.features ?? []
  const first = features.find(f => f.properties.provenance.source !== 'none') ?? features[0] ?? data.value?.fields.features[0]
  if (!first) return null
  const { source, imported_at, borrowed_from_year } = first.properties.provenance
  const text = t(`app.plots.provenance.${source}`, { year: harvestYear.value, date: moment(imported_at), from: borrowed_from_year })
  const missing = features.filter(f => f.geometry === null).length
  return missing && source !== 'none' ? `${text} · ${t('app.plots.withoutGeometry', missing)}` : text
})

// The Plot filter lives in the address too: ?group=active&crop=WINTERROGGEN&crop=...
const filter = computed<PlotFilter>({
  get: () => {
    const group = typeof route.query.group === 'string' ? route.query.group as PlotGroup : null
    const crops = ([] as unknown[]).concat(route.query.crop ?? []).filter((c): c is string => typeof c === 'string')
    return { group, crops }
  },
  set: ({ group, crops }) => {
    const query = { ...route.query, group: group ?? undefined, crop: crops.length ? crops : undefined }
    router.replace({ query })
  }
})
const filtering = computed(() => filter.value.group !== null || filter.value.crops.length > 0)

const visiblePlots = computed(() => (data.value?.plots.features ?? []).filter(f => matchesFilter(f.properties, filter.value)))
const mapPlots = computed(() => data.value ? { ...data.value.plots, features: visiblePlots.value } : null)

const groups = computed(() => {
  if (!data.value) return []
  return data.value.fields.features
    .map(field => ({
      field: field.properties,
      plots: visiblePlots.value
        .filter(plot => plot.properties.field.id === field.id)
        .map(plot => plot.properties)
    }))
    .filter(group => !filtering.value || group.plots.length > 0)
})

// Keep the open Plot in view when it is opened from the map.
watch(selected, async (id) => {
  if (!id || !import.meta.client) return
  await nextTick()
  document.querySelector(`[data-plot-id="${id}"]`)?.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
})
</script>

<template>
  <div
    v-if="!farm"
    class="max-w-2xl"
  >
    <h1 class="text-3xl font-semibold text-highlighted sm:text-4xl">
      {{ t('app.farm.noneTitle') }}
    </h1>
    <p class="mt-3 text-lg text-muted">
      {{ t('app.farm.noneLead') }}
    </p>
    <UButton
      class="mt-6"
      icon="i-lucide-plus"
      :label="t('app.farm.createTitle')"
      @click="creating = true"
    />
    <AppCreateFarmDialog v-model:open="creating" />
  </div>

  <div v-else>
    <div
      v-if="years.length === 0 && status !== 'pending'"
      class="max-w-2xl"
    >
      <h1 class="text-3xl font-semibold text-highlighted">
        {{ farm.name }}
      </h1>
      <UAlert
        class="mt-6"
        color="neutral"
        variant="subtle"
        icon="i-lucide-map"
        :title="t('app.plots.emptyTitle')"
        :description="isAdmin ? t('app.plots.empty') : t('app.plots.emptyReadOnly')"
      >
        <template
          v-if="isAdmin"
          #actions
        >
          <UButton
            icon="i-lucide-upload"
            :label="t('app.plots.upload')"
            data-testid="upload-areas"
            @click="uploadOpen = true"
          />
        </template>
      </UAlert>
    </div>

    <div
      v-else
      class="grid gap-6 lg:h-[calc(100dvh-9rem)] lg:grid-cols-[30rem_minmax(0,1fr)] 2xl:grid-cols-[34rem_minmax(0,1fr)]"
    >
      <section class="flex min-h-0 min-w-0 flex-col">
        <div class="flex items-center justify-between gap-3">
          <h1 class="truncate text-3xl font-semibold text-highlighted">
            {{ farm.name }}
          </h1>
          <UButton
            v-if="isAdmin"
            icon="i-lucide-upload"
            color="neutral"
            variant="outline"
            size="sm"
            :label="t('app.plots.upload')"
            data-testid="upload-areas"
            @click="uploadOpen = true"
          />
        </div>
        <p
          v-if="data"
          class="mt-1 flex items-center gap-1.5 text-sm text-muted"
        >
          <span>
            {{ t('app.plots.fieldCount', data.fields.features.length) }}
            · {{ t('app.plots.plotCount', data.plots.features.length) }}
            <template v-if="filtering">
              · {{ t('app.plots.filter.shown', { n: visiblePlots.length }) }}
            </template>
          </span>
          <UTooltip
            v-if="provenance"
            :text="provenance"
          >
            <span
              class="inline-flex cursor-help text-dimmed"
              tabindex="0"
              data-testid="plots-provenance"
            >
              <UIcon
                name="i-lucide-info"
                class="size-3.5"
                aria-hidden="true"
              />
              <span class="sr-only">{{ provenance }}</span>
            </span>
          </UTooltip>
        </p>
        <AppPlotFilterPills
          v-if="data && data.plots.features.length"
          v-model="filter"
          class="mt-3"
          :plots="data.plots.features.map(f => f.properties)"
        />
        <AppLockNotice
          :year="harvestYear"
          class="mt-3"
        />

        <div
          v-if="data && data.plots.features.length"
          class="mt-3 flex min-h-9 items-center gap-2 rounded-lg px-1 text-sm"
          :class="{ 'border border-primary/40 bg-primary/5 px-3': picked.length || multiMode }"
          data-testid="picked-bar"
        >
          <span
            v-if="picked.length"
            class="min-w-0 flex-1 truncate"
          >
            {{ t('app.plots.picked', picked.length) }} · {{ hectares(pickedArea) }}
          </span>
          <span
            v-else
            class="min-w-0 flex-1 truncate text-xs text-dimmed"
          >
            {{ multiMode ? t('app.plots.multiHint') : t('app.plots.pickHint') }}
          </span>
          <UButton
            v-if="picked.length"
            size="xs"
            icon="i-lucide-plus"
            :label="t('app.plots.taskForPicked')"
            data-testid="task-for-picked"
            @click="taskOpen = true"
          />
          <UButton
            size="xs"
            color="neutral"
            :variant="multiMode ? 'soft' : 'ghost'"
            icon="i-lucide-list-checks"
            :label="multiMode || picked.length ? undefined : t('app.plots.multiMode')"
            :aria-label="t('app.plots.multiMode')"
            :aria-pressed="multiMode"
            :title="t('app.plots.multiMode')"
            data-testid="multi-mode"
            @click="multiMode = !multiMode"
          />
          <UButton
            v-if="picked.length || multiMode"
            size="xs"
            color="neutral"
            variant="ghost"
            icon="i-lucide-x"
            :aria-label="t('app.plots.clearPicked')"
            @click="clearPicked"
          />
        </div>

        <div class="mt-3 min-h-0 flex-1 space-y-5 overflow-y-auto pr-1">
          <div
            v-for="group in groups"
            :key="group.field.id"
          >
            <div
              class="flex items-baseline justify-between gap-3 border-b border-default pb-1.5"
              :class="{ 'cursor-pointer': multiMode }"
              :title="t('app.plots.pickField', { number: group.field.number })"
              @click="onFieldClick($event, group.plots.map(p => p.id))"
            >
              <h2
                class="flex min-w-0 items-baseline gap-2 text-sm"
                :aria-label="[t('app.plots.field', { number: group.field.number }), group.field.name].filter(Boolean).join(' · ')"
                data-testid="field-heading"
              >
                <span class="tabular-nums text-muted">{{ group.field.number }}</span>
                <span class="truncate font-semibold text-highlighted">{{ group.field.name ?? t('app.plots.field', { number: group.field.number }) }}</span>
              </h2>
              <span class="shrink-0 text-xs text-muted">
                {{ landUseLabel(group.field.land_use_name) }} · {{ hectares(group.field.declared_area_ha) }}
              </span>
            </div>
            <ul class="mt-1.5 space-y-0.5">
              <li
                v-for="plot in group.plots"
                :key="plot.id"
                :data-plot-id="plot.id"
              >
                <div class="flex items-center">
                  <button
                    type="button"
                    class="flex min-w-0 flex-1 items-center gap-3 rounded-md px-2 py-2 text-left transition-colors"
                    :class="picked.includes(plot.id) ? 'bg-primary/15 ring-1 ring-primary/40' : selected === plot.id ? 'bg-accented' : hovered === plot.id ? 'bg-elevated' : 'hover:bg-elevated'"
                    :aria-expanded="selected === plot.id"
                    :aria-pressed="picked.length ? picked.includes(plot.id) : undefined"
                    data-testid="plot-row"
                    @click="onPlotClick($event, plot.id)"
                    @mouseenter="hovered = plot.id"
                    @mouseleave="hovered = null"
                    @focus="hovered = plot.id"
                    @blur="hovered = null"
                  >
                    <span
                      class="size-3 shrink-0 rounded-sm"
                      :style="{ backgroundColor: landUseColor(plot.land_use_category) }"
                      aria-hidden="true"
                    />
                    <span class="min-w-0 flex-1 truncate text-sm">
                      <span class="font-medium text-highlighted">
                        <span class="tabular-nums">{{ plot.number }}:</span> {{ landUseLabel(plot.land_use_name) }}
                      </span>
                      <span
                        v-if="plot.provenance.source === 'borrowed'"
                        class="text-xs text-muted"
                      > · {{ t('app.plots.provisional') }}</span>
                      <span
                        v-else-if="plot.provenance.source === 'none'"
                        class="text-xs text-muted"
                      > · {{ t('app.plots.noGeometry') }}</span>
                    </span>
                    <span class="shrink-0 text-sm tabular-nums text-toned">
                      {{ hectares(plot.declared_area_ha) }}
                    </span>
                    <UIcon
                      :name="picked.includes(plot.id) ? 'i-lucide-check' : selected === plot.id ? 'i-lucide-chevron-up' : 'i-lucide-chevron-down'"
                      class="size-4 shrink-0"
                      :class="picked.includes(plot.id) ? 'text-primary' : 'text-muted'"
                    />
                  </button>
                </div>
                <AppPlotPanel
                  v-if="selected === plot.id"
                  :key="panelVersion"
                  class="mt-1 mb-3 ml-2"
                  :farm-id="farm.id"
                  :plot="plot"
                  :members="members ?? []"
                />
              </li>
            </ul>
          </div>
        </div>
      </section>

      <section class="h-[60vh] min-h-80 lg:h-auto">
        <AppFarmMap
          v-if="data && mapPlots"
          :plots="mapPlots"
          :fields="data.fields"
          :hovered-id="hovered"
          :selected-id="selected"
          :picked-ids="picked"
          @hover="hovered = $event"
          @select="onMapPlot"
          @pick="pick"
        />
      </section>
    </div>

    <AppTaskEditor
      v-if="farm"
      v-model:open="taskOpen"
      :farm-id="farm.id"
      :task="null"
      :members="members ?? []"
      :harvest-year="harvestYear"
      :preset-plot-ids="picked"
      @changed="onPickedTaskCreated"
    />
    <AppAreaUploadDialog
      v-if="isAdmin"
      v-model:open="uploadOpen"
      @uploaded="onUploaded"
    />
  </div>
</template>
