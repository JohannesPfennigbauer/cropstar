<script setup lang="ts">
import type { Schemas } from '@cropstar/api-client'
import type { Activity } from '~/utils/activities'

type Plot = Schemas['PlotProperties']
type Task = Schemas['TaskOut']

/** What a Plot has: where its data comes from, open Tasks and the Operation Log, compactly. */
const props = defineProps<{ farmId: string, plot: Plot, members: Schemas['MemberOut'][] }>()
const emit = defineEmits<{ changed: [] }>()

const { t } = useI18n()
const taskName = useTaskName()
const api = useApi()
const localePath = useLocalePath()
const { moment } = useFormat()
const { summary } = useOperationDetails()
const { lockOf } = useHarvestYear()
const { membership } = useAuth()

const { data: tasks, refresh: refreshTasks } = useAsyncData(
  () => `plot-tasks-${props.plot.id}`,
  async () => (await api.GET('/api/farms/{farm_id}/tasks', {
    params: { path: { farm_id: props.farmId }, query: { plot_id: props.plot.id, status: ['open'] } }
  })).data ?? [],
  { watch: [() => props.plot.id] }
)
const { data: log, refresh: refreshLog } = useAsyncData(
  () => `plot-log-${props.plot.id}`,
  async () => (await api.GET('/api/farms/{farm_id}/plots/{plot_id}/operations', {
    params: { path: { farm_id: props.farmId, plot_id: props.plot.id } }
  })).data ?? [],
  { watch: [() => props.plot.id] }
)

// Operations of earlier Harvest Years on the same ground: part of the Activities in both views.
const { data: earlierLog } = useAsyncData(
  () => `plot-earlier-log-${props.plot.id}`,
  async () => (await api.GET('/api/farms/{farm_id}/plots/{plot_id}/operations/earlier', {
    params: { path: { farm_id: props.farmId, plot_id: props.plot.id } }
  })).data ?? [],
  { watch: [() => props.plot.id] }
)

const locked = computed(() => lockOf(props.plot.harvest_year) !== null)
const canEditKg = computed(() => membership.value?.role === 'admin' && !locked.value)

// The Field's cadastral municipality, edited in place; kept here until the Plots reload.
const kgNumber = ref(props.plot.field.kg_number)
watch(() => props.plot.field.kg_number, (value) => {
  kgNumber.value = value
})
const kgEditing = ref(false)
const toast = useToast()
async function saveKg(value: number | null): Promise<boolean> {
  const { data, response } = await api.PATCH('/api/farms/{farm_id}/fields/{field_id}', {
    params: { path: { farm_id: props.farmId, field_id: props.plot.field.id } },
    body: { kg_number: value }
  })
  if (!data) {
    toast.add({ title: t(response.status === 409 ? 'app.plots.kg.locked' : 'app.inlineEdit.failed'), color: 'error', icon: 'i-lucide-circle-alert' })
    return false
  }
  kgNumber.value = data.kg_number
  emit('changed')
  return true
}

const source = computed(() => t(`app.plots.sourceValue.${props.plot.provenance.source}`, {
  year: props.plot.harvest_year,
  date: moment(props.plot.provenance.imported_at),
  from: props.plot.provenance.borrowed_from_year
}))

// An Operation in the log: its type and the Task's title, or type and implement without one.
function logTitle(entry: Schemas['OperationLogEntry']): string {
  const kind = t(`app.operationTypes.${entry.operation_type}`)
  if (entry.task_title) return `${kind} · ${entry.task_title}`
  return taskName({ title: null, operation_type: entry.operation_type, details: entry.actual_details, inputName: entry.actual_input?.farm_input.name })
}

// Activities: Open Tasks and the Operation Log of this Plot, shown as a spiral (default) or a table.
const activities = computed<Activity[]>(() => [
  ...(tasks.value ?? []).map(task => ({
    key: `task-${task.id}`,
    done: false,
    date: taskDate(task),
    title: taskName(task),
    detail: task.operation_type ? t(`app.operationTypes.${task.operation_type}`) : '',
    operationType: task.operation_type,
    priority: task.priority,
    harvestYear: props.plot.harvest_year,
    task
  })),
  ...(log.value ?? []).map(entry => ({
    key: `log-${entry.operation_id}`,
    done: true,
    // An Operation recorded without a day counts on the day it was completed.
    date: entry.performed_on ?? entry.completed_at?.slice(0, 10) ?? null,
    title: logTitle(entry),
    detail: summary(entry.actual_details, entry.actual_input),
    operationType: entry.operation_type,
    priority: 'none' as const,
    applied: entry.actual_input,
    harvestYear: props.plot.harvest_year
  }))
])

const earlier = computed<Activity[]>(() => (earlierLog.value ?? []).map(entry => ({
  key: `earlier-${entry.operation_id}`,
  done: true,
  date: entry.performed_on ?? entry.completed_at?.slice(0, 10) ?? null,
  title: logTitle(entry),
  detail: summary(entry.actual_details, entry.actual_input),
  operationType: entry.operation_type,
  priority: 'none' as const,
  applied: entry.actual_input,
  harvestYear: entry.harvest_year,
  origin: { fieldNumber: entry.field_number, plotNumber: entry.plot_number, overlap: entry.overlap }
})))

const withEarlier = computed(() => [...earlier.value, ...activities.value])

const view = useState<'spiral' | 'table'>('plot-activities-view', () => 'spiral')

const editorOpen = ref(false)
const editing = ref<Task | null>(null)
function openEditor(task: Task | null) {
  editing.value = task
  editorOpen.value = true
}

async function changed() {
  await Promise.all([refreshTasks(), refreshLog()])
  emit('changed')
}
</script>

<template>
  <div
    class="space-y-3 border-l-2 border-primary/40 py-2 pr-1 pl-3 text-sm"
    data-testid="plot-panel"
  >
    <p
      class="flex items-start gap-1.5 text-xs text-muted"
      data-testid="plot-source"
    >
      <UIcon
        name="i-lucide-file-check"
        class="mt-0.5 size-3.5 shrink-0"
      />
      {{ source }}
    </p>
    <p
      class="flex items-center gap-1.5 text-xs text-muted"
      data-testid="plot-kg"
    >
      <UIcon
        name="i-lucide-map-pinned"
        class="size-3.5 shrink-0"
      />
      {{ t('app.plots.field', { number: plot.field.number }) }} · {{ t('app.plots.kg.label') }}
      <AppInlineNumber
        v-model:editing="kgEditing"
        :value="kgNumber"
        :display="kgNumber === null ? t('app.plots.kg.none') : String(kgNumber)"
        :editable="canEditKg"
        :label="t('app.plots.kg.label')"
        :min="1"
        :max="99999"
        integer
        :save="saveKg"
        :class="{ 'text-warning': kgNumber === null }"
        data-testid="plot-kg-value"
      />
    </p>
    <AppCropRotation
      :farm-id="farmId"
      :plot="plot"
    />
    <AppLockNotice :year="plot.harvest_year" />

    <div>
      <div class="flex items-center justify-between gap-2">
        <ULink
          :to="localePath({ path: '/app/tasks', query: { plot: plot.id } })"
          class="inline-flex items-center gap-1 font-semibold text-highlighted hover:text-primary"
          data-testid="plot-history-link"
        >
          {{ t('app.plots.history') }}
          <UIcon
            name="i-lucide-arrow-right"
            class="size-3.5"
          />
        </ULink>
        <div class="flex items-center gap-2">
          <UButton
            size="xs"
            variant="soft"
            icon="i-lucide-plus"
            :label="t('app.plots.newTask')"
            :disabled="locked"
            :title="locked ? t('app.harvestYear.locked', { year: plot.harvest_year }) : undefined"
            data-testid="new-plot-task"
            @click="openEditor(null)"
          />
          <div
            class="flex rounded-md border border-default p-0.5"
            role="group"
            :aria-label="t('app.activities.view.label')"
          >
            <UButton
              size="xs"
              :variant="view === 'table' ? 'soft' : 'ghost'"
              :color="view === 'table' ? 'primary' : 'neutral'"
              icon="i-lucide-table-2"
              :aria-label="t('app.activities.view.table')"
              :aria-pressed="view === 'table'"
              :title="t('app.activities.view.table')"
              data-testid="activities-view-table"
              @click="view = 'table'"
            />
            <UButton
              size="xs"
              :variant="view === 'spiral' ? 'soft' : 'ghost'"
              :color="view === 'spiral' ? 'primary' : 'neutral'"
              icon="i-lucide-orbit"
              :aria-label="t('app.activities.view.spiral')"
              :aria-pressed="view === 'spiral'"
              :title="t('app.activities.view.spiral')"
              data-testid="activities-view-spiral"
              @click="view = 'spiral'"
            />
          </div>
        </div>
      </div>
      <template v-if="withEarlier.length">
        <AppActivitySpiral
          v-if="view === 'spiral'"
          :activities="withEarlier"
          @select="activity => activity.task && openEditor(activity.task)"
        />
        <AppActivityTable
          v-else
          :activities="withEarlier"
          @select="activity => activity.task && openEditor(activity.task)"
        />
      </template>
      <p
        v-else
        class="mt-1 text-xs text-muted"
      >
        {{ t('app.plots.historyEmpty') }}
      </p>
    </div>

    <AppTaskEditor
      v-model:open="editorOpen"
      :farm-id="farmId"
      :task="editing"
      :members="members"
      :harvest-year="plot.harvest_year"
      :preset-plot-ids="[plot.id]"
      @changed="changed()"
    />
  </div>
</template>
