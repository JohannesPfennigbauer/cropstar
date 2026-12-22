<script setup lang="ts">
import type { ChoiceField, OperationDetails, OperationTypeCode } from '~/utils/operation-details'
import { DETAIL_FIELDS, detailsProblem, TELLING_DETAIL } from '~/utils/operation-details'
import { isoWeekYear, likelyWeekYear, mondayOfWeek } from '~/utils/operations-plan'
import type { OperationState } from '~/utils/operations-plan'
import { isoWeek } from '~/utils/dates'

// The three details of an Operation (type, telling detail, week) and, on demand, all others.
type Plan = Pick<OperationState, 'operation_type' | 'planned_details' | 'planned_week'>

const props = defineProps<{
  harvestYear: number
  initial: { type: OperationTypeCode | null, details: OperationDetails | null, week: string | null }
  /** The weeks of the Operations before and after it in the row. */
  neighbours?: { previous?: string | null, next?: string | null }
  existing?: boolean
}>()

const emit = defineEmits<{ save: [plan: Plan], remove: [] }>()

const { t } = useI18n()
const { data: farmInputs } = useFarmInputs()

const NONE = '__none'
const TYPES = Object.keys(DETAIL_FIELDS) as OperationTypeCode[]

const type = ref<OperationTypeCode | null>(props.initial.type)
const details = ref<OperationDetails>(structuredClone(toRaw(props.initial.details)) ?? { type: props.initial.type ?? 'tillage' } as OperationDetails)
const week = ref<string | number>(props.initial.week ? isoWeek(props.initial.week) : '')
const year = ref(props.initial.week ? isoWeekYear(props.initial.week) : props.harvestYear)
const all = ref(false)

function pickType(value: OperationTypeCode) {
  if (value === type.value) return
  type.value = value
  details.value = { type: value, note: details.value.note } as OperationDetails
  guessYear()
}

// A changed week gets its most likely year again, which can still be chosen otherwise.
function guessYear() {
  const n = Number(week.value)
  if (n) year.value = likelyWeekYear(n, props.harvestYear, type.value, props.neighbours?.previous, props.neighbours?.next)
}

const telling = computed(() => {
  if (!type.value) return null
  const key = type.value === 'fertilisation' ? 'farm_input_id' : TELLING_DETAIL[type.value]?.key
  return DETAIL_FIELDS[type.value].find(f => f.key === key) ?? null
})

const tellingItems = computed(() => {
  const field = telling.value
  if (!field) return []
  const current = (details.value as Record<string, unknown>)[field.key]
  if (field.kind === 'input') {
    return [{ label: '–', value: NONE }, ...(farmInputs.value ?? [])
      .filter(i => i.kind === field.inputKind && (!i.archived_at || i.id === current))
      .map(i => ({ label: i.name, value: i.id }))]
  }
  const { group, options } = field as ChoiceField
  return [{ label: '–', value: NONE }, ...options.map(o => ({ label: t(`app.details.values.${group}.${o}`), value: o as string }))]
})

const tellingValue = computed({
  get: () => String((details.value as Record<string, unknown>)[telling.value?.key ?? ''] ?? NONE),
  set: (value: string) => {
    const next = { ...details.value, [telling.value!.key]: value === NONE ? undefined : value } as Record<string, unknown>
    if (telling.value!.key === 'farm_input_id' && type.value === 'fertilisation') {
      const unit = unitsFor((farmInputs.value ?? []).find(i => i.id === value)?.unit)
      if (unit && !unit.includes(String(next.unit))) next.unit = next.amount === undefined ? undefined : unit[0]
    }
    details.value = next as OperationDetails
  }
})

const monday = computed(() => week.value === '' ? null : mondayOfWeek(year.value, Number(week.value)))
const invalidWeek = computed(() => week.value !== '' && !monday.value)
const problem = computed(() => detailsProblem(details.value))
const valid = computed(() => type.value !== null && !invalidWeek.value && !problem.value)

function save() {
  if (!valid.value) return
  emit('save', { operation_type: type.value!, planned_week: monday.value, planned_details: cleanDetails(details.value) })
}
</script>

<template>
  <form
    class="space-y-3"
    data-testid="operation-editor"
    @submit.prevent="save"
  >
    <div class="flex flex-wrap gap-1">
      <UButton
        v-for="value in TYPES"
        :key="value"
        type="button"
        size="xs"
        :color="value === type ? 'primary' : 'neutral'"
        :variant="value === type ? 'solid' : 'outline'"
        :label="t(`app.operationTypes.${value}`)"
        :aria-pressed="value === type"
        :data-testid="`operation-type-${value}`"
        @click="pickType(value)"
      />
    </div>
    <div class="flex items-end gap-2">
      <UFormField
        :label="t('app.planning.operations.week')"
        size="sm"
        class="w-16 shrink-0"
      >
        <UInput
          v-model="week"
          type="number"
          min="1"
          max="53"
          :autofocus="initial.type !== null"
          data-testid="operation-week"
          @update:model-value="guessYear"
        />
      </UFormField>
      <UFormField
        :label="t('app.planning.operations.year')"
        size="sm"
        class="w-20 shrink-0"
      >
        <USelect
          v-model="year"
          :items="[harvestYear - 1, harvestYear]"
          class="w-full"
          data-testid="operation-year"
        />
      </UFormField>
      <UFormField
        v-if="telling && !all"
        :label="telling.kind === 'input' ? t(`app.details.fields.input.${telling.inputKind}`) : t(`app.details.fields.${telling.key}`)"
        size="sm"
        class="min-w-0 flex-1"
      >
        <USelect
          v-model="tellingValue"
          :items="tellingItems"
          class="w-full"
          data-testid="operation-detail"
        />
      </UFormField>
    </div>
    <p
      v-if="invalidWeek"
      class="text-xs text-error"
    >
      {{ t('app.planning.operations.invalidWeek', { year }) }}
    </p>
    <template v-if="all && type">
      <AppOperationDetailsForm
        v-model="details"
        size="sm"
      />
      <p
        v-if="problem"
        class="text-xs text-error"
      >
        {{ t(`app.details.errors.${problem}`) }}
      </p>
    </template>
    <div class="flex items-center gap-2">
      <UButton
        v-if="type"
        type="button"
        size="xs"
        color="neutral"
        variant="link"
        class="px-0"
        :label="t(all ? 'app.planning.operations.fewerDetails' : 'app.planning.operations.allDetails')"
        data-testid="operation-all-details"
        @click="all = !all"
      />
      <span class="flex-1" />
      <UButton
        v-if="existing"
        type="button"
        size="xs"
        color="error"
        variant="ghost"
        icon="i-lucide-trash-2"
        :label="t('app.planning.operations.delete')"
        data-testid="operation-delete"
        @click="emit('remove')"
      />
      <UButton
        type="submit"
        size="xs"
        :disabled="!valid"
        :label="t('app.planning.operations.save')"
        data-testid="operation-save"
      />
    </div>
  </form>
</template>
