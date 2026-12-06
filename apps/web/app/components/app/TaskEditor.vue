<script setup lang="ts">
import { z } from 'zod'
import type { FormSubmitEvent } from '@nuxt/ui'
import type { Schemas } from '@cropstar/api-client'
import type { OperationDetails, OperationTypeCode } from '~/utils/operation-details'
import type { Pill } from '~/utils/pills'

type Task = Schemas['TaskOut']
type Member = Schemas['MemberOut']
type Command = 'complete' | 'reopen' | 'discard' | 'restore'

const props = defineProps<{
  farmId: string
  /** The Task to edit; null creates a new one. */
  task: Task | null
  members: Member[]
  /** Which Harvest Year's Fields and Plots to offer when the Task has none yet. */
  harvestYear: number | null
  /** Plots preselected for a new Task, e.g. when created from a Plot's page. */
  presetPlotIds?: string[]
  /** Status and due date preselected for a new Task, e.g. from a cell of the board. */
  presetStageId?: string | null
  presetDueDate?: string | null
  /** Type and title preselected for a new Task, e.g. from the board's quick entry. */
  presetOperationType?: string | null
  presetTitle?: string | null
}>()
const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ changed: [] }>()

const { t, te } = useI18n()
const api = useApi()
const toast = useToast()
const { me, membership } = useAuth()
const { moment } = useFormat()
const taskName = useTaskName()
const { lockOf } = useHarvestYear()

// Duplicating turns the open Task into a new one with the same contents, ready to adjust.
const copying = ref(false)
const current = computed(() => copying.value ? null : props.task)

const NOBODY = 'nobody'
const GENERAL = 'general'
const canRecordDone = computed(() => membership.value?.role !== 'advisor')

const schema = computed(() => z.object({
  title: z.string().trim().max(200),
  description: z.string().max(5000),
  due_date: z.string(),
  priority: z.enum(['none', 'low', 'normal', 'high']),
  assignee: z.string(),
  areas: z.array(z.string()),
  operation_type: z.string(),
  stage_id: z.string(),
  planned_details: z.custom<OperationDetails | null>().superRefine((details, context) => {
    const problem = detailsProblem(details)
    if (problem) context.addIssue({ code: 'custom', message: t(`app.details.errors.${problem}`) })
  }),
  done: z.boolean()
}).refine(
  data => data.operation_type === GENERAL || data.areas.some(a => a.startsWith('plot:')),
  { message: t('app.operations.needsPlot'), path: ['areas'] }
).refine(
  // A general Task is only its title; an Operation is named by its type and implement.
  data => data.operation_type !== GENERAL || data.title.length > 0,
  { message: t('app.validation.required'), path: ['title'] }
))
type Schema = z.output<typeof schema.value>

function emptyState() {
  return {
    title: props.task ? props.task.title ?? '' : props.presetTitle ?? '',
    description: props.task?.description ?? '',
    due_date: props.task ? props.task.due_date ?? '' : props.presetDueDate ?? '',
    priority: props.task?.priority ?? 'none' as Schemas['Priority'],
    assignee: props.task ? props.task.assignee?.id ?? NOBODY : defaultAssignee(),
    areas: props.task
      ? [...props.task.fields.map(f => `field:${f.id}`), ...props.task.plots.map(p => `plot:${p.id}`)]
      : areasLocked.value ? [] : (props.presetPlotIds ?? []).map(id => `plot:${id}`),
    operation_type: props.task ? props.task.operation_type ?? GENERAL : props.presetOperationType ?? GENERAL,
    stage_id: props.task?.stage_id ?? props.presetStageId ?? stageItems.value[0]?.value ?? '',
    planned_details: props.task
      ? props.task.planned_details ?? (props.task.operation_type ? emptyDetails(props.task.operation_type as OperationTypeCode) : null)
      : props.presetOperationType ? emptyDetails(props.presetOperationType as OperationTypeCode) : null,
    done: false
  }
}

// A Task's areas all come from one Harvest Year: the Task's own, else the one in view.
const areaYear = computed(() => props.task?.harvest_year ?? props.harvestYear)
// A new Task cannot refer to a Locked Harvest Year, so it offers no areas and no Operations.
const areasLocked = computed(() => !current.value && lockOf(areaYear.value) !== null)

const { data: areaOptions } = useAsyncData(
  () => `task-areas-${props.farmId}-${areaYear.value}`,
  async () => {
    if (areaYear.value === null) return null
    const params = { path: { farm_id: props.farmId }, query: { harvest_year: areaYear.value } }
    const [fields, plots] = await Promise.all([
      api.GET('/api/farms/{farm_id}/fields', { params }),
      api.GET('/api/farms/{farm_id}/plots', { params })
    ])
    return { fields: fields.data?.features ?? [], plots: plots.data?.features ?? [] }
  },
  { watch: [areaYear, () => props.farmId] }
)

const { data: stages } = useAsyncData(
  () => `task-stages-${props.farmId}`,
  async () => (await api.GET('/api/farms/{farm_id}/task-stages', {
    params: { path: { farm_id: props.farmId } }
  })).data ?? []
)
const stageItems = computed(() => (stages.value ?? []).map(stage => ({ label: stage.name, value: stage.id })))

const state = reactive(emptyState())
const isOperation = computed(() => state.operation_type !== GENERAL)

const { data: operationTypes } = useAsyncData(
  () => `operation-types-${props.farmId}`,
  async () => (await api.GET('/api/farms/{farm_id}/operation-types', {
    params: { path: { farm_id: props.farmId } }
  })).data ?? []
)
const typeItems = computed<Pill[]>(() => [
  { label: t('app.operations.general'), value: GENERAL, icon: 'i-lucide-list-checks' },
  ...(operationTypes.value ?? []).map(type => ({
    label: t(`app.operationTypes.${type.code}`),
    value: type.code,
    icon: operationIcon(type.code)
  }))
])

const { data: farmInputs } = useFarmInputs()

// What an untitled Operation will be called, shown where the title would go.
const titlePlaceholder = computed(() => isOperation.value
  ? taskName({
      title: null,
      operation_type: state.operation_type,
      details: state.planned_details,
      inputName: farmInputs.value?.find(i => i.id === (state.planned_details as { farm_input_id?: string | null } | null)?.farm_input_id)?.name
    })
  : '')

// Operations concern Plots only, so Fields drop out of the picker for them.
watch(isOperation, (operation) => {
  if (operation) state.areas = state.areas.filter(a => a.startsWith('plot:'))
})
// Each Operation Type has its own details; switching type starts them afresh.
watch(() => state.operation_type, (type) => {
  if (type === GENERAL) state.planned_details = null
  else if (state.planned_details?.type !== type) state.planned_details = emptyDetails(type as OperationTypeCode)
})

const completing = ref(false)
const completeOnly = ref<string[] | undefined>(undefined)
function openCompletion(only?: string[]) {
  completeOnly.value = only
  completing.value = true
}

// Plots only, named so they can be found by number, Field name or crop: "1.2 Hausacker · Mais".
// Fields are offered only where an existing Task already refers to one, so it can be removed.
const areaItems = computed(() => {
  if (!areaOptions.value) return []
  const fieldsById = new Map(areaOptions.value.fields.map(f => [f.id, f.properties]))
  const plots = [...areaOptions.value.plots]
    .sort((a, b) => a.properties.field.number - b.properties.field.number || a.properties.number - b.properties.number)
    .map((p) => {
      const field = fieldsById.get(p.properties.field.id)
      const place = [`${p.properties.field.number}.${p.properties.number}`, field?.name].filter(Boolean).join(' ')
      return { label: `${place} · ${landUseLabel(p.properties.land_use_name)}`, value: `plot:${p.id}` }
    })
  const fields = areaOptions.value.fields
    .filter(f => state.areas.includes(`field:${f.id}`))
    .map(f => ({
      label: [t('app.plots.field', { number: f.properties.number }), f.properties.name].filter(Boolean).join(' · '),
      value: `field:${f.id}`
    }))
  return [...fields, ...plots]
})

const errorCode = ref<string | null>(null)
const busy = ref(false)
const confirmingDelete = ref(false)

watch(open, (isOpen) => {
  if (!isOpen) return
  copying.value = false
  Object.assign(state, emptyState())
  errorCode.value = null
  confirmingDelete.value = false
})

const priorityItems = computed<Pill<Schemas['Priority']>[]>(() => [...PRIORITIES].reverse()
  .map(value => ({ label: t(`app.tasks.priority.${value}`), value, dot: PRIORITY_DOT[value] })))

// One click for today, tomorrow or the end of this or next week; the calendar for anything else.
const today = todayIso()
const dateItems = computed<Pill[]>(() => {
  // Recording done work: when it happened, not when it is due.
  if (state.done) {
    return [
      { label: t('app.tasks.when.today'), value: today },
      { label: t('app.tasks.when.yesterday'), value: addDaysIso(today, -1) }
    ]
  }
  const thisSunday = addDaysIso(weekStartIso(today), 6)
  const items = [
    { label: t('app.tasks.when.today'), value: today },
    { label: t('app.tasks.when.tomorrow'), value: addDaysIso(today, 1) },
    { label: t('app.tasks.when.thisWeek'), value: thisSunday },
    { label: t('app.tasks.when.nextWeek'), value: addDaysIso(thisSunday, 7) }
  ]
  return items.filter((item, i) => items.findIndex(other => other.value === item.value) === i)
})

// A new Task can also be recorded as already Done: the last pill of the status row.
const DONE_CHOICE = '__done'
const statusItems = computed<Pill[]>(() => {
  if (current.value && current.value.status !== 'open') return []
  const items: Pill[] = [...stageItems.value]
  if (!current.value && canRecordDone.value) items.push({ label: t('app.tasks.status.done'), value: DONE_CHOICE, icon: 'i-lucide-check' })
  return items
})
const statusChoice = computed({
  get: () => state.done ? DONE_CHOICE : state.stage_id,
  set: (value: string) => {
    state.done = value === DONE_CHOICE
    if (state.done) state.due_date ||= today
    else state.stage_id = value
  }
})

// Pills while the team is small, a dropdown beyond that. You yourself come first.
const ASSIGNEE_PILLS = 6
const assignable = computed(() => props.members.filter(m => m.assignable))
const assigneeItems = computed<Pill[]>(() => [
  ...[...assignable.value]
    .sort((a, b) => Number(b.user.id === me.value?.user.id) - Number(a.user.id === me.value?.user.id))
    .map(m => ({
      label: m.user.id === me.value?.user.id ? t('app.tasks.me') : m.user.email.split('@')[0]!,
      value: m.user.id,
      icon: 'i-lucide-user'
    })),
  { label: t('app.tasks.nobody'), value: NOBODY }
])

function defaultAssignee(): string {
  const self = me.value?.user.id
  return self && props.members.some(m => m.assignable && m.user.id === self) ? self : NOBODY
}

const form = useTemplateRef('form')
// The dialog would focus the first pill; the title input takes the focus itself (autofocus).
const keepFocusForTitle = (event: Event) => event.preventDefault()

const allowed = computed(() => new Set(current.value?.allowed_actions ?? []))
const readOnly = computed(() => current.value !== null && !allowed.value.has('edit_task'))

function person(value: Schemas['PersonOut'] | null) {
  return value?.email ?? t('app.tasks.formerMember')
}

// Task rules answer with their own codes; those with a translation are shown as such.
function codeOf(error: unknown) {
  const detail = (error as { detail?: unknown } | undefined)?.detail
  return typeof detail === 'string' && te(`app.tasks.errors.${detail}`) ? detail : apiErrorCode(error)
}

async function onSubmit(event: FormSubmitEvent<Schema>) {
  busy.value = true
  errorCode.value = null
  const fields = {
    title: event.data.title || null,
    description: event.data.description || null,
    due_date: event.data.due_date || null,
    priority: event.data.priority,
    assignee_id: event.data.assignee === NOBODY ? null : event.data.assignee,
    field_ids: event.data.areas.filter(a => a.startsWith('field:')).map(a => a.slice(6)),
    plot_ids: event.data.areas.filter(a => a.startsWith('plot:')).map(a => a.slice(5)),
    planned_details: isOperation.value ? cleanDetails(event.data.planned_details) : null,
    ...(event.data.stage_id ? { stage_id: event.data.stage_id } : {})
  }
  const path = { farm_id: props.farmId }
  const result = current.value
    ? await api.PATCH('/api/farms/{farm_id}/tasks/{task_id}', {
        params: { path: { ...path, task_id: current.value.id } },
        body: fields
      })
    : await api.POST('/api/farms/{farm_id}/tasks', {
        params: { path },
        body: {
          ...fields,
          done: canRecordDone.value && event.data.done,
          operation_type: isOperation.value ? event.data.operation_type : null
        }
      })
  busy.value = false
  if (!result.data) {
    errorCode.value = codeOf(result.error)
    return
  }
  toast.add({ title: t(current.value ? 'app.tasks.saved' : 'app.tasks.created'), color: 'success', icon: 'i-lucide-check' })
  open.value = false
  emit('changed')
}

function duplicate() {
  const wasOpen = props.task?.status === 'open'
  copying.value = true
  state.done = false
  if (!wasOpen) state.stage_id = stageItems.value[0]?.value ?? ''
  // A new Task cannot refer to a Locked Harvest Year.
  if (areasLocked.value) {
    state.areas = []
    state.operation_type = GENERAL
  }
  errorCode.value = null
}

async function run(command: Command) {
  if (!current.value) return
  busy.value = true
  const { data, error } = await api.POST('/api/farms/{farm_id}/tasks/{task_id}/{command}', {
    params: { path: { farm_id: props.farmId, task_id: current.value.id, command } }
  })
  busy.value = false
  if (!data) {
    errorCode.value = codeOf(error)
    return
  }
  toast.add({ title: t(`app.tasks.did.${command}`), color: 'success', icon: 'i-lucide-check' })
  open.value = false
  emit('changed')
}

async function remove() {
  if (!current.value) return
  busy.value = true
  const { response, error } = await api.DELETE('/api/farms/{farm_id}/tasks/{task_id}', {
    params: { path: { farm_id: props.farmId, task_id: current.value.id } }
  })
  busy.value = false
  if (response.status !== 204) {
    errorCode.value = codeOf(error)
    return
  }
  toast.add({ title: t('app.tasks.deleted'), color: 'neutral', icon: 'i-lucide-trash-2' })
  open.value = false
  emit('changed')
}
</script>

<template>
  <UModal
    v-model:open="open"
    :content="{ onOpenAutoFocus: keepFocusForTitle }"
    :ui="{ content: 'sm:max-w-2xl' }"
    :title="current ? t('app.tasks.editTitle') : t('app.tasks.newTitle')"
    :description="current
      ? [t(`app.tasks.status.${current.status}`), current.operation_type && t(`app.operationTypes.${current.operation_type}`)].filter(Boolean).join(' · ')
      : copying && task ? t('app.tasks.copyOf', { task: taskName(task) }) : t('app.tasks.newHint')"
  >
    <template #body>
      <div
        v-if="confirmingDelete"
        class="space-y-4"
      >
        <UAlert
          color="warning"
          variant="subtle"
          icon="i-lucide-triangle-alert"
          :title="t('app.tasks.deleteTitle')"
          :description="t('app.tasks.deleteWarning')"
        />
        <div class="flex flex-wrap justify-end gap-2">
          <UButton
            color="neutral"
            variant="ghost"
            :label="t('app.tasks.cancel')"
            @click="confirmingDelete = false"
          />
          <UButton
            v-if="allowed.has('discard_task')"
            color="neutral"
            variant="outline"
            icon="i-lucide-archive"
            :label="t('app.tasks.discardInstead')"
            :loading="busy"
            @click="run('discard')"
          />
          <UButton
            color="error"
            icon="i-lucide-trash-2"
            :label="t('app.tasks.deleteForever')"
            :loading="busy"
            data-testid="confirm-delete"
            @click="remove"
          />
        </div>
      </div>

      <AppLockNotice
        v-if="!confirmingDelete && current?.harvest_year"
        :year="current.harvest_year"
        class="mb-4"
      />
      <UAlert
        v-if="!confirmingDelete && areasLocked"
        color="neutral"
        variant="subtle"
        icon="i-lucide-lock"
        :description="t('app.harvestYear.lockedAreas', { year: areaYear })"
        class="mb-4"
        data-testid="areas-locked"
      />

      <UForm
        v-if="!confirmingDelete"
        id="task-form"
        ref="form"
        :schema="schema"
        :state="state"
        :validate-on="['input']"
        :disabled="readOnly"
        class="space-y-4"
        @submit="onSubmit"
        @keydown.ctrl.enter.prevent="form?.submit()"
        @keydown.meta.enter.prevent="form?.submit()"
      >
        <!-- What: subject and text, like an email -->
        <div class="divide-y divide-default rounded-lg border border-default">
          <UFormField
            name="title"
            :ui="{ error: 'px-3 pb-2' }"
          >
            <UInput
              v-model="state.title"
              variant="none"
              size="lg"
              autofocus
              :autofocus-delay="50"
              :aria-label="t('app.tasks.fields.title')"
              :placeholder="isOperation ? titlePlaceholder : t('app.tasks.fields.title')"
              class="w-full"
              :ui="{ base: 'font-semibold' }"
            />
          </UFormField>
          <UTextarea
            v-model="state.description"
            variant="none"
            :rows="2"
            autoresize
            :aria-label="t('app.tasks.fields.description')"
            :placeholder="t('app.tasks.descriptionPlaceholder')"
            class="w-full"
          />
        </div>

        <!-- Which work, planned how, where -->
        <div
          v-if="(!current && !areasLocked) || (isOperation && state.planned_details) || current?.operation_type || (areaYear !== null && !areasLocked)"
          class="space-y-3"
        >
          <UFormField
            v-if="!current && !areasLocked"
            name="operation_type"
          >
            <AppPillGroup
              v-model="state.operation_type"
              :items="typeItems"
              :label="t('app.operations.kind')"
              size="sm"
              data-testid="operation-type"
            />
          </UFormField>
          <UFormField
            v-if="isOperation && state.planned_details"
            :label="t('app.operations.planned')"
            name="planned_details"
            data-testid="planned-details"
          >
            <AppOperationDetailsForm
              v-model="state.planned_details"
              class="mt-1 rounded-md border border-default p-3"
            />
          </UFormField>
          <UFormField
            v-if="areaYear !== null && !areasLocked"
            :label="t('app.tasks.fields.areas')"
            :hint="String(areaYear)"
            name="areas"
          >
            <USelectMenu
              v-model="state.areas"
              :items="areaItems"
              value-key="value"
              multiple
              :search-input="{ placeholder: t('app.tasks.searchAreas') }"
              :placeholder="t('app.tasks.wholeFarm')"
              class="w-full"
              data-testid="task-areas"
            />
          </UFormField>
          <AppOperationList
            v-if="current?.operation_type"
            :farm-id="farmId"
            :task="current"
            @changed="emit('changed')"
            @complete="(id: string) => openCompletion([id])"
          />
        </div>

        <!-- When, how urgent, by whom: one compact block -->
        <div class="grid grid-cols-[5.5rem_minmax(0,1fr)] items-center gap-x-3 gap-y-2.5 rounded-lg bg-elevated/50 p-3">
          <template v-if="statusItems.length">
            <span class="text-xs text-muted">{{ t('app.tasks.fields.stage') }}</span>
            <AppPillGroup
              v-model="statusChoice"
              :items="statusItems"
              :label="t('app.tasks.fields.stage')"
              size="sm"
              data-testid="task-stage"
            />
          </template>
          <span class="text-xs text-muted">{{ state.done ? t('app.tasks.fields.doneOn') : t('app.tasks.fields.dueDate') }}</span>
          <div class="flex flex-wrap items-center gap-1.5">
            <UInput
              v-model="state.due_date"
              type="date"
              size="xs"
              class="w-34"
              :aria-label="state.done ? t('app.tasks.fields.doneOn') : t('app.tasks.fields.dueDate')"
            />
            <AppPillGroup
              v-model="state.due_date"
              :items="dateItems"
              :label="t('app.tasks.when.label')"
              size="sm"
              data-testid="due-date-quick"
            />
          </div>
          <span class="text-xs text-muted">{{ t('app.tasks.fields.priority') }}</span>
          <AppPillGroup
            v-model="state.priority"
            :items="priorityItems"
            :label="t('app.tasks.fields.priority')"
            size="sm"
            data-testid="task-priority-pills"
          />
          <span class="text-xs text-muted">{{ t('app.tasks.fields.assignee') }}</span>
          <AppPillGroup
            v-if="assigneeItems.length <= ASSIGNEE_PILLS + 1"
            v-model="state.assignee"
            :items="assigneeItems"
            :label="t('app.tasks.fields.assignee')"
            size="sm"
            data-testid="task-assignee"
          />
          <USelect
            v-else
            v-model="state.assignee"
            :items="assigneeItems"
            size="xs"
            class="w-full"
            :aria-label="t('app.tasks.fields.assignee')"
            data-testid="task-assignee"
          />
        </div>

        <UAlert
          v-if="errorCode"
          color="error"
          variant="subtle"
          icon="i-lucide-circle-alert"
          :description="t(`app.tasks.errors.${errorCode}`, t('app.errors.unknown'))"
        />

        <dl
          v-if="current"
          class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 border-t border-default pt-3 text-xs text-muted"
        >
          <dt>{{ t('app.tasks.createdBy') }}</dt>
          <dd>{{ person(current.created_by) }} · {{ moment(current.created_at) }}</dd>
          <template v-if="current.completed_at">
            <dt>{{ t('app.tasks.completedBy') }}</dt>
            <dd>{{ person(current.completed_by) }} · {{ moment(current.completed_at) }}</dd>
          </template>
          <template v-if="current.imported">
            <dt>{{ t('app.tasks.source') }}</dt>
            <dd data-testid="task-imported">
              {{ t('app.tasks.importedFrom', { date: moment(current.imported.imported_at) }) }}
            </dd>
          </template>
        </dl>
      </UForm>
    </template>

    <template
      v-if="!confirmingDelete"
      #footer
    >
      <div class="flex w-full flex-wrap items-center gap-2">
        <template v-if="current">
          <UButton
            v-if="allowed.has('complete_task')"
            icon="i-lucide-check"
            color="primary"
            variant="soft"
            :label="t('app.tasks.actions.complete')"
            :loading="busy"
            data-testid="complete-task"
            @click="current.operation_type ? openCompletion() : run('complete')"
          />
          <UButton
            v-if="allowed.has('reopen_task')"
            icon="i-lucide-rotate-ccw"
            color="neutral"
            variant="soft"
            :label="t('app.tasks.actions.reopen')"
            :loading="busy"
            @click="run('reopen')"
          />
          <UButton
            v-if="allowed.has('restore_task')"
            icon="i-lucide-archive-restore"
            color="neutral"
            variant="soft"
            :label="t('app.tasks.actions.restore')"
            :loading="busy"
            @click="run('restore')"
          />
          <UButton
            v-if="allowed.has('discard_task')"
            icon="i-lucide-archive"
            color="neutral"
            variant="ghost"
            :label="t('app.tasks.actions.discard')"
            :loading="busy"
            @click="run('discard')"
          />
          <UButton
            icon="i-lucide-copy"
            color="neutral"
            variant="ghost"
            :label="t('app.tasks.actions.duplicate')"
            data-testid="duplicate-task"
            @click="duplicate"
          />
          <UButton
            v-if="allowed.has('delete_task')"
            icon="i-lucide-trash-2"
            color="error"
            variant="ghost"
            :aria-label="t('app.tasks.actions.delete')"
            data-testid="delete-task"
            @click="confirmingDelete = true"
          />
        </template>
        <UButton
          v-if="!readOnly"
          type="submit"
          form="task-form"
          class="ml-auto"
          :loading="busy"
          :label="current ? t('app.tasks.save') : t('app.tasks.create')"
        />
      </div>
    </template>
  </UModal>
  <AppCompleteOperations
    v-if="current?.operation_type"
    v-model:open="completing"
    :farm-id="farmId"
    :task="current"
    :only="completeOnly"
    @changed="emit('changed')"
  />
</template>
