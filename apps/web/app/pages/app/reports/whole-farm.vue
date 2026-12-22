<script setup lang="ts">
import type { Schemas } from '@cropstar/api-client'
import { plotNumbers } from '~/utils/crop-log'
import { fixAction, incompleteRows, kgN, wholeFarmMissing } from '~/utils/fertiliser-report'
import type { MissingItem } from '~/utils/fertiliser-report'

definePageMeta({ layout: 'app', wide: true })

const { t, locale } = useI18n()
const localePath = useLocalePath()
const api = useApi()
const { farm, membership } = useAuth()
const { selected: year } = useHarvestYear()

useSeoMeta({ title: () => t('app.reports.wholeFarm.title') })

const canWriteInputs = computed(() => membership.value?.role === 'admin' || membership.value?.role === 'worker')

const { data: report, refresh, status } = await useAsyncData('whole-farm-report', async () => {
  if (!farm.value || year.value === null) return null
  const { data } = await api.GET('/api/farms/{farm_id}/harvest-years/{year}/fertiliser-report', {
    params: { path: { farm_id: farm.value.id, year: year.value } }
  })
  return data ?? null
}, { watch: [() => farm.value?.id, year] })

const header = computed(() => report.value?.header ?? null)
const locked = computed(() => report.value?.lock !== null && report.value?.lock !== undefined)
// What only the whole farm lacks; gaps of single Plots are fixed in the Field Balance.
const farmMissing = computed(() => wholeFarmMissing(report.value?.whole_farm.missing ?? []))
const incompletePlots = computed(() => incompleteRows(report.value?.rows ?? []).length)
const excludedApplied = computed(() => (report.value?.rows ?? []).filter(row => row.excluded && row.applied_parts.length))

const inputOpen = ref(false)
const editingInput = ref<Schemas['FarmInputOut'] | null>(null)

function canFix(item: MissingItem): boolean {
  const kind = fixAction(item)?.kind
  return kind === 'settings' || (kind === 'input' && Boolean(item.farm_input_id))
}

async function fix(item: MissingItem) {
  const action = fixAction(item)
  if (!action || !farm.value) return
  if (action.kind === 'settings') return navigateTo(localePath('/app/farm'))
  if (action.kind === 'input' && item.farm_input_id) {
    const { data } = await api.GET('/api/farms/{farm_id}/farm-inputs/{input_id}', {
      params: { path: { farm_id: farm.value.id, input_id: item.farm_input_id } }
    })
    if (!data) return
    editingInput.value = data
    inputOpen.value = true
  }
}

function missingLabel(item: MissingItem): string {
  const text = t(`app.fertiliserReport.missing.${item.what}`)
  return item.farm_input_name ? `${text}: ${item.farm_input_name}` : text
}
</script>

<template>
  <AppReportPreview
    :title="t('app.reports.wholeFarm.title')"
    :lead="t('app.reports.wholeFarm.lead')"
    :printable="Boolean(report)"
    print-testid="print-whole-farm"
  >
    <UAlert
      v-if="!farm"
      color="neutral"
      variant="subtle"
      icon="i-lucide-tractor"
      :description="t('app.fertiliserReport.noFarm')"
    />
    <UAlert
      v-else-if="year === null"
      color="neutral"
      variant="subtle"
      icon="i-lucide-wheat"
      :description="t('app.fertiliserReport.noYear')"
    />

    <template v-else-if="report && header">
      <div class="space-y-3 print:hidden">
        <UAlert
          color="neutral"
          variant="subtle"
          :icon="report.lock ? 'i-lucide-lock' : 'i-lucide-lock-open'"
          :description="t(report.lock ? 'app.fertiliserReport.locked' : 'app.fertiliserReport.open', { year: report.harvest_year })"
        />
        <UAlert
          v-if="farmMissing.length || incompletePlots"
          color="warning"
          variant="subtle"
          icon="i-lucide-circle-alert"
          :title="t('app.fertiliserReport.incompleteTitle')"
          :description="t('app.fertiliserReport.incompleteLead')"
          data-testid="whole-farm-incomplete"
        >
          <template #actions>
            <ul class="w-full divide-y divide-default text-sm">
              <li
                v-for="(item, index) in farmMissing"
                :key="index"
                class="flex flex-wrap items-center justify-between gap-2 py-1.5"
                data-testid="whole-farm-missing"
              >
                <span class="font-medium">{{ missingLabel(item) }}</span>
                <UButton
                  v-if="canFix(item)"
                  size="xs"
                  color="neutral"
                  variant="outline"
                  icon="i-lucide-pencil"
                  :label="t(`app.fertiliserReport.fix.${fixAction(item)?.kind}`)"
                  :data-testid="`fix-${item.what}`"
                  @click="fix(item)"
                />
              </li>
              <li
                v-if="incompletePlots"
                class="flex flex-wrap items-center justify-between gap-2 py-1.5"
                data-testid="whole-farm-incomplete-plots"
              >
                <span>{{ t('app.reports.wholeFarm.incompletePlots', { count: incompletePlots }, incompletePlots) }}</span>
                <UButton
                  size="xs"
                  color="neutral"
                  variant="outline"
                  icon="i-lucide-scale"
                  :to="localePath('/app/reports/field-balance')"
                  :label="t('app.reports.wholeFarm.toFieldBalance')"
                />
              </li>
            </ul>
          </template>
        </UAlert>
      </div>

      <article
        class="rounded-lg border border-default bg-default p-4 sm:p-6 print:border-0 print:p-0"
        data-testid="whole-farm-report"
      >
        <AppReportHeader
          :title="t('app.reports.wholeFarm.title')"
          :header="header"
          :year="report.harvest_year"
        />

        <UAlert
          class="mt-4"
          color="neutral"
          variant="outline"
          icon="i-lucide-scale"
          :title="t('app.fertiliserReport.disclaimerTitle')"
          :description="t('app.fertiliserReport.disclaimer')"
          data-testid="fertiliser-report-disclaimer"
        />

        <AppReportSettings
          class="mt-6"
          :settings="report.settings"
          :year="report.harvest_year"
        />

        <AppWholeFarmReport
          :report="report.whole_farm"
          :sources="report.sources"
        />

        <section
          v-if="excludedApplied.length"
          class="mt-6 text-sm"
          data-testid="whole-farm-excluded-applied"
        >
          <h3 class="font-semibold text-highlighted">
            {{ t('app.fertiliserReport.wholeFarm.excludedApplied') }}
          </h3>
          <ul class="mt-1 space-y-0.5">
            <li
              v-for="row in excludedApplied"
              :key="row.plot.id"
            >
              <span class="tabular-nums">{{ plotNumbers([row.plot]) }}</span>
              {{ landUseLabel(row.plot.land_use_name) }}:
              {{ row.applied.value === null ? t('app.fertiliserReport.notAssessable') : `${kgN(row.applied.value, locale)} kg N/ha` }}
              <span class="text-xs text-muted">({{ t('app.fertiliserReport.wholeFarm.excludedAppliedHint') }})</span>
            </li>
          </ul>
        </section>

        <AppReportSources
          :sources="report.sources"
          :year="report.harvest_year"
          :locked="locked"
        />
      </article>
    </template>

    <div
      v-else-if="status === 'pending'"
      class="h-40 animate-pulse rounded-lg bg-elevated"
    />

    <AppFarmInputEditor
      v-if="farm"
      v-model:open="inputOpen"
      :farm-id="farm.id"
      :input="editingInput"
      :can-write="canWriteInputs"
      @changed="refresh()"
    />
  </AppReportPreview>
</template>
