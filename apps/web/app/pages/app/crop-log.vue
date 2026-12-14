<script setup lang="ts">
import type { Schemas } from '@cropstar/api-client'
import { activityLabel, logAmount, plotNumbers } from '~/utils/crop-log'

definePageMeta({ layout: 'app', wide: true })

type Task = Schemas['TaskOut']

const { t, locale } = useI18n()
const api = useApi()
const localePath = useLocalePath()
const { farm } = useAuth()
const { day, moment } = useFormat()
const { selected: year } = useHarvestYear()

useSeoMeta({ title: () => t('app.cropLog.title') })

const intlLocale = computed(() => locale.value === 'en' ? 'en-GB' : 'de-AT')

const { data: log, refresh, status } = await useAsyncData('crop-log', async () => {
  if (!farm.value || year.value === null) return null
  const { data } = await api.GET('/api/farms/{farm_id}/harvest-years/{year}/crop-log', {
    params: { path: { farm_id: farm.value.id, year: year.value } }
  })
  return data ?? null
}, { watch: [() => farm.value?.id, year] })

const { data: members } = await useAsyncData('crop-log-members', async () => {
  if (!farm.value) return []
  return (await api.GET('/api/farms/{farm_id}/members', { params: { path: { farm_id: farm.value.id } } })).data ?? []
}, { watch: [() => farm.value?.id] })

const header = computed(() => log.value?.header ?? null)
const address = computed(() => {
  const h = header.value
  if (!h) return ''
  const town = [h.postcode, h.town].filter(Boolean).join(' ')
  return [h.street, town].filter(Boolean).join(', ')
})

// Admins are told what the printout's header still lacks; others never see the farm identity.
const identityGaps = computed(() => {
  const h = header.value
  if (!h?.identity_visible) return []
  return [
    !h.holder_name && t('app.cropLog.header.holder'),
    !address.value && t('app.cropLog.header.address'),
    !h.ama_farm_number && t('app.cropLog.header.farmNumber')
  ].filter((gap): gap is string => Boolean(gap))
})

const producedOn = day(new Date().toISOString().slice(0, 10))

// Dates in full numeric form, as on paper records: "13.10.2025".
function logDate(value: string): string {
  const [y, m, d] = value.split('-').map(Number)
  return new Intl.DateTimeFormat(intlLocale.value, { day: '2-digit', month: '2-digit', year: 'numeric', timeZone: 'UTC' })
    .format(new Date(Date.UTC(y!, m! - 1, d!)))
}

function amount(line: Schemas['CropLogLine']): string {
  if (line.amount === null || !line.unit) return ''
  return `${logAmount(line.amount, line.unit, intlLocale.value)} ${t(`app.cropLog.units.${line.unit}`)}`
}

function origin(task: Schemas['LogTask']): string {
  return task.imported
    ? t('app.cropLog.imported', { date: moment(task.imported.imported_at) })
    : t('app.cropLog.recorded')
}

function missing(item: Schemas['IncompleteOperationOut']): string {
  return t('app.cropLog.missingList', { fields: item.missing.map(m => t(`app.cropLog.missing.${m}`)).join(', ') })
}

// A line's Tasks open in the Task editor, to check or correct them.
const editorOpen = ref(false)
const editing = ref<Task | null>(null)

async function openTask(taskId: string) {
  if (!farm.value) return
  const { data } = await api.GET('/api/farms/{farm_id}/tasks/{task_id}', {
    params: { path: { farm_id: farm.value.id, task_id: taskId } }
  })
  if (!data) return
  editing.value = data
  editorOpen.value = true
}

function print() {
  window.print()
}
</script>

<template>
  <div class="space-y-6">
    <div class="flex flex-wrap items-start justify-between gap-4 print:hidden">
      <div>
        <h1 class="text-3xl font-semibold text-highlighted">
          {{ t('app.cropLog.title') }}
        </h1>
        <p class="mt-1 max-w-2xl text-sm text-muted">
          {{ t('app.cropLog.lead') }}
        </p>
      </div>
      <UButton
        v-if="log"
        icon="i-lucide-printer"
        :label="t('app.cropLog.print')"
        data-testid="print-crop-log"
        @click="print"
      />
    </div>

    <UAlert
      v-if="!farm"
      color="neutral"
      variant="subtle"
      icon="i-lucide-tractor"
      :description="t('app.cropLog.noFarm')"
    />
    <UAlert
      v-else-if="year === null"
      color="neutral"
      variant="subtle"
      icon="i-lucide-wheat"
      :description="t('app.cropLog.noYear')"
    />

    <template v-else-if="log && header">
      <div class="space-y-3 print:hidden">
        <UAlert
          color="neutral"
          variant="subtle"
          :icon="log.lock ? 'i-lucide-lock' : 'i-lucide-lock-open'"
          :description="t(log.lock ? 'app.cropLog.locked' : 'app.cropLog.open', { year: log.harvest_year })"
          data-testid="crop-log-lock"
        />
        <UAlert
          v-if="identityGaps.length"
          color="warning"
          variant="subtle"
          icon="i-lucide-id-card"
          :description="t('app.cropLog.identityMissing', { fields: identityGaps.join(', ') })"
          :actions="[{ label: t('app.cropLog.toFarm'), to: localePath('/app/farm'), color: 'neutral', variant: 'outline' }]"
          data-testid="crop-log-identity-missing"
        />
        <UAlert
          v-if="log.incomplete.length"
          color="warning"
          variant="subtle"
          icon="i-lucide-circle-alert"
          :title="t('app.cropLog.incompleteTitle')"
          :description="t('app.cropLog.incompleteLead')"
          data-testid="crop-log-incomplete"
        >
          <template #actions>
            <ul class="w-full divide-y divide-default text-sm">
              <li
                v-for="item in log.incomplete"
                :key="item.operation_id"
                class="flex flex-wrap items-center justify-between gap-2 py-1.5"
                data-testid="crop-log-incomplete-row"
              >
                <span>
                  <span class="tabular-nums">{{ item.performed_on ? day(item.performed_on) : '–' }}</span>
                  · {{ plotNumbers([item.plot]) }}
                  · {{ t(`app.operationTypes.${item.operation_type}`) }}
                  · <span class="font-medium">{{ missing(item) }}</span>
                </span>
                <UButton
                  size="xs"
                  color="neutral"
                  variant="outline"
                  icon="i-lucide-pencil"
                  :label="t('app.cropLog.openTask')"
                  @click="openTask(item.task_id)"
                />
              </li>
            </ul>
          </template>
        </UAlert>
      </div>

      <article
        class="rounded-lg border border-default bg-default p-4 sm:p-6 print:border-0 print:p-0"
        data-testid="crop-log"
      >
        <header class="flex flex-wrap items-end justify-between gap-4 border-b border-default pb-4">
          <div>
            <h2 class="font-display text-2xl font-semibold text-highlighted">
              {{ t('app.cropLog.title') }}
            </h2>
            <p class="text-sm text-muted">
              {{ t('app.cropLog.header.farm') }}: {{ header.farm_name }}
            </p>
          </div>
          <dl class="grid grid-cols-[auto_auto] gap-x-4 gap-y-0.5 text-sm">
            <template v-if="header.holder_name">
              <dt class="text-muted">
                {{ t('app.cropLog.header.holder') }}
              </dt>
              <dd data-testid="crop-log-holder">
                {{ header.holder_name }}
              </dd>
            </template>
            <template v-if="address">
              <dt class="text-muted">
                {{ t('app.cropLog.header.address') }}
              </dt>
              <dd>{{ address }}</dd>
            </template>
            <template v-if="header.ama_farm_number">
              <dt class="text-muted">
                {{ t('app.cropLog.header.farmNumber') }}
              </dt>
              <dd class="tabular-nums">
                {{ header.ama_farm_number }}
              </dd>
            </template>
            <dt class="text-muted">
              {{ t('app.cropLog.header.harvestYear') }}
            </dt>
            <dd class="font-semibold tabular-nums">
              {{ log.harvest_year }}
            </dd>
          </dl>
        </header>

        <div
          v-if="log.lines.length"
          class="overflow-x-auto print:overflow-visible"
        >
          <table class="mt-4 w-full text-left text-sm print:text-xs">
            <thead class="border-b border-default text-xs text-muted">
              <tr>
                <th class="py-2 pr-3 font-medium whitespace-nowrap">
                  {{ t('app.cropLog.columns.date') }}
                </th>
                <th class="py-2 pr-3 font-medium whitespace-nowrap">
                  {{ t('app.cropLog.columns.plots') }}
                </th>
                <th class="py-2 pr-3 font-medium">
                  {{ t('app.cropLog.columns.crop') }}
                </th>
                <th class="py-2 pr-3 font-medium">
                  {{ t('app.cropLog.columns.activity') }}
                </th>
                <th class="py-2 pr-3 font-medium">
                  {{ t('app.cropLog.columns.product') }}
                </th>
                <th class="py-2 pr-3 text-right font-medium whitespace-nowrap">
                  {{ t('app.cropLog.columns.amount') }}
                </th>
                <th class="py-2 font-medium print:hidden">
                  {{ t('app.cropLog.columns.origin') }}
                </th>
              </tr>
            </thead>
            <tbody class="divide-y divide-default">
              <tr
                v-for="(line, index) in log.lines"
                :key="index"
                class="align-top break-inside-avoid"
                data-testid="crop-log-line"
              >
                <td class="py-1.5 pr-3 whitespace-nowrap tabular-nums">
                  {{ line.performed_on ? logDate(line.performed_on) : '–' }}
                </td>
                <td class="py-1.5 pr-3 tabular-nums">
                  {{ plotNumbers(line.plots) }}
                </td>
                <td class="py-1.5 pr-3">
                  {{ line.land_use_name }}
                </td>
                <td class="py-1.5 pr-3">
                  {{ activityLabel(t, line.operation_type, line.detail) }}
                </td>
                <td class="py-1.5 pr-3">
                  {{ line.farm_input?.name ?? '' }}
                </td>
                <td class="py-1.5 pr-3 text-right whitespace-nowrap tabular-nums">
                  {{ amount(line) }}
                </td>
                <td class="py-1 print:hidden">
                  <div class="flex flex-wrap gap-1">
                    <UButton
                      v-for="task in line.tasks"
                      :key="task.id"
                      size="xs"
                      color="neutral"
                      variant="ghost"
                      :icon="task.imported ? 'i-lucide-file-spreadsheet' : 'i-lucide-pencil-line'"
                      :label="origin(task)"
                      :title="t('app.cropLog.openTask')"
                      data-testid="crop-log-task"
                      @click="openTask(task.id)"
                    />
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p
          v-else
          class="mt-4 text-sm text-muted"
        >
          {{ t('app.cropLog.empty', { year: log.harvest_year }) }}
        </p>

        <footer class="mt-6 border-t border-default pt-3 text-xs text-muted">
          {{ t('app.cropLog.footer', { date: producedOn }) }}
        </footer>
      </article>
    </template>

    <div
      v-else-if="status === 'pending'"
      class="h-40 animate-pulse rounded-lg bg-elevated"
    />

    <AppTaskEditor
      v-if="farm"
      v-model:open="editorOpen"
      :farm-id="farm.id"
      :task="editing"
      :members="members ?? []"
      :harvest-year="year"
      @changed="refresh()"
    />
  </div>
</template>
