<script setup lang="ts">
import type { Schemas } from '@cropstar/api-client'
import { parseDecimal } from '~/utils/inline-edit'
import type { BalancePlan } from '~/utils/fertilisation-plan'

// Everything the balance needs to know about one Plot and cannot derive (Admins).
const props = defineProps<{
  farmId: string
  plan: BalancePlan
  predecessorClasses: Schemas['PredecessorClassOut'][]
}>()

const emit = defineEmits<{ saved: [] }>()

const { t, te } = useI18n()
const localePath = useLocalePath()
const api = useApi()
const toast = useToast()
const { decimal } = useFormat()

const AUTO = '__auto'
const row = computed(() => props.plan.planned)
const d = row.value.details
const text = (value: number | string | null | undefined) => value === null || value === undefined ? '' : String(value).replace('.', ',')

const initial = {
  expected: text(d.expected_yield_t_per_ha),
  variant: d.crop_variant ?? AUTO,
  level: d.yield_level ?? AUTO,
  reason: d.yield_level_reason ?? '',
  legume: d.legume_cap_condition,
  cap: text(d.cap_kg_n_per_ha),
  source: d.cap_source ?? '',
  predecessor: d.predecessor_class ?? AUTO,
  coverCrop: d.cover_crop_credit ?? AUTO,
  carry: text(d.starting_carry),
  note: d.fertilisation_note ?? '',
  kg: text(row.value.plot.kg_number),
  ackerzahl: text(row.value.plot.ackerzahl)
}
const draft = reactive({ ...initial })
const busy = ref(false)

const entersCap = computed(() => row.value.crop?.basis === 'entered_cap' || row.value.cap.missing.includes('crop_not_listed'))
const expectedPlaceholder = computed(() => props.plan.assumption?.yield_t_per_ha != null
  ? decimal(props.plan.assumption.yield_t_per_ha)
  : '')

const levelItems = computed(() => [
  { label: t('app.fertiliserReport.levelFromYield'), value: AUTO },
  ...(['low', 'medium', 'high1', 'high2', 'high3'] as const).map(value => ({ label: t(`app.fertiliserReport.levels.${value}`), value }))
])
const predecessorItems = computed(() => [
  { label: t('app.fertiliserReport.creditFromPredecessors'), value: AUTO },
  ...props.predecessorClasses.map(c => ({ label: `${c.label} · ${decimal(c.credit)} kg N/ha`, value: c.key }))
])
const variantItems = computed(() => [
  { label: t('app.fertiliserReport.variantAuto'), value: AUTO },
  ...row.value.variant_options.map(o => ({ label: o.label, value: o.key }))
])
const coverCropItems = computed(() => [
  { label: t('app.fertiliserReport.coverCrop.unstated'), value: AUTO },
  ...(['none', 'used_over_60', 'unused_over_60'] as const).map(value => ({ label: t(`app.fertiliserReport.coverCrop.${value}`), value }))
])

class Invalid extends Error {}

function number(value: string): number | null {
  const parsed = parseDecimal(value)
  if (parsed !== null && Number.isNaN(parsed)) throw new Invalid()
  return parsed
}

const chosen = (value: string) => value === AUTO ? null : value

/** Only what changed, so that nothing else is overwritten. */
function changes(): { plot: Partial<Schemas['PlotFertilisation']>, field: { kg_number?: number | null, ackerzahl?: number | null } } {
  const changed = (key: keyof typeof initial) => draft[key] !== initial[key]
  const plot: Partial<Schemas['PlotFertilisation']> = {}
  if (changed('expected')) plot.expected_yield_t_per_ha = number(draft.expected) as never
  if (changed('variant')) plot.crop_variant = chosen(draft.variant)
  if (changed('level') || changed('reason')) {
    plot.yield_level = chosen(draft.level) as Schemas['YieldLevel'] | null
    plot.yield_level_reason = plot.yield_level ? draft.reason : null
  }
  if (changed('legume')) plot.legume_cap_condition = draft.legume
  if (changed('cap') || changed('source')) {
    plot.cap_kg_n_per_ha = number(draft.cap) as never
    plot.cap_source = plot.cap_kg_n_per_ha === null ? null : draft.source
  }
  if (changed('predecessor')) plot.predecessor_class = chosen(draft.predecessor)
  if (changed('coverCrop')) plot.cover_crop_credit = chosen(draft.coverCrop) as Schemas['CoverCropCredit'] | null
  if (changed('carry')) plot.starting_carry = number(draft.carry) as never
  if (changed('note')) plot.fertilisation_note = draft.note
  const field: { kg_number?: number | null, ackerzahl?: number | null } = {}
  if (changed('kg')) field.kg_number = number(draft.kg)
  if (changed('ackerzahl')) field.ackerzahl = number(draft.ackerzahl)
  return { plot, field }
}

function fail(detail: unknown) {
  const key = typeof detail === 'string' ? `app.fertiliserReport.detailErrors.${detail}` : ''
  toast.add({ title: key && te(key) ? t(key) : t('app.inlineEdit.failed'), color: 'error', icon: 'i-lucide-circle-alert' })
}

async function save() {
  let body: ReturnType<typeof changes>
  try {
    body = changes()
  }
  catch (error) {
    if (error instanceof Invalid) return fail('invalid_number')
    throw error
  }
  busy.value = true
  const path = { farm_id: props.farmId }
  if (Object.keys(body.field).length) {
    const { data, error } = await api.PATCH('/api/farms/{farm_id}/fields/{field_id}', {
      params: { path: { ...path, field_id: row.value.plot.field_id } },
      body: body.field
    })
    if (!data) {
      busy.value = false
      return fail((error as { detail?: unknown } | undefined)?.detail)
    }
  }
  if (Object.keys(body.plot).length) {
    const { data, error } = await api.PATCH('/api/farms/{farm_id}/plots/{plot_id}/fertilisation', {
      params: { path: { ...path, plot_id: row.value.plot.id } },
      body: body.plot as Schemas['PlotFertilisation']
    })
    if (!data) {
      busy.value = false
      emit('saved')
      return fail((error as { detail?: unknown } | undefined)?.detail)
    }
  }
  busy.value = false
  emit('saved')
}
</script>

<template>
  <form
    class="space-y-3 text-sm"
    data-testid="plot-details-form"
    @submit.prevent="save"
  >
    <p class="font-medium text-highlighted">
      {{ t('app.planning.fertilisation.detailsTitle', { plot: `${row.plot.field_number}.${row.plot.number}`, crop: landUseLabel(row.plot.land_use_name) }) }}
    </p>
    <div class="grid grid-cols-2 gap-2">
      <UFormField
        :label="t('app.planning.fertilisation.expectedYield')"
        size="sm"
      >
        <UInput
          v-model="draft.expected"
          inputmode="decimal"
          :placeholder="expectedPlaceholder"
          data-testid="detail-expected-yield"
        />
      </UFormField>
      <UFormField
        v-if="row.variant_options.length"
        :label="t('app.fertiliserReport.variant')"
        size="sm"
      >
        <USelect
          v-model="draft.variant"
          :items="variantItems"
          class="w-full"
          data-testid="detail-variant"
        />
      </UFormField>
      <UFormField
        :label="t('app.fertiliserReport.columns.level')"
        size="sm"
      >
        <USelect
          v-model="draft.level"
          :items="levelItems"
          class="w-full"
          data-testid="detail-level"
        />
      </UFormField>
      <UFormField
        v-if="draft.level !== AUTO"
        :label="t('app.fertiliserReport.levelReason')"
        :help="t('app.fertiliserReport.levelReasonHelp')"
        size="sm"
        class="col-span-2"
      >
        <UInput
          v-model="draft.reason"
          class="w-full"
          data-testid="detail-level-reason"
        />
      </UFormField>
    </div>
    <template v-if="row.legume_condition_applies">
      <UCheckbox
        v-model="draft.legume"
        :label="t('app.fertiliserReport.legumeCondition')"
        data-testid="detail-legume"
      />
      <p class="text-xs text-muted">
        {{ t('app.fertiliserReport.legumeConditionHelp') }}
      </p>
    </template>
    <div
      v-else-if="entersCap"
      class="grid grid-cols-2 gap-2"
    >
      <UFormField
        :label="t('app.fertiliserReport.enteredCap')"
        size="sm"
      >
        <UInput
          v-model="draft.cap"
          inputmode="decimal"
          data-testid="detail-cap"
        />
      </UFormField>
      <UFormField
        :label="t('app.fertiliserReport.enteredCapSource')"
        size="sm"
      >
        <UInput
          v-model="draft.source"
          class="w-full"
          data-testid="detail-cap-source"
        />
      </UFormField>
    </div>
    <UFormField
      :label="t('app.fertiliserReport.columns.credit')"
      :help="t('app.fertiliserReport.creditHelp')"
      size="sm"
    >
      <USelectMenu
        v-model="draft.predecessor"
        :items="predecessorItems"
        value-key="value"
        class="w-full"
        data-testid="detail-predecessor"
      />
    </UFormField>
    <UFormField
      :label="t('app.fertiliserReport.coverCrop.label')"
      :help="t('app.fertiliserReport.coverCrop.help')"
      size="sm"
    >
      <USelect
        v-model="draft.coverCrop"
        :items="coverCropItems"
        class="w-full"
        data-testid="detail-cover-crop"
      />
    </UFormField>
    <div class="grid grid-cols-3 gap-2">
      <UFormField
        v-if="row.carry_basis !== 'not_participating'"
        :label="t('app.fertiliserReport.startingCarry')"
        size="sm"
      >
        <UInput
          v-model="draft.carry"
          inputmode="decimal"
          data-testid="detail-carry"
        />
      </UFormField>
      <UFormField
        :label="t('app.plots.kg.label')"
        size="sm"
      >
        <UInput
          v-model="draft.kg"
          inputmode="numeric"
          data-testid="detail-kg"
        />
      </UFormField>
      <UFormField
        :label="t('app.fertiliserReport.columns.ackerzahl')"
        size="sm"
      >
        <UInput
          v-model="draft.ackerzahl"
          inputmode="numeric"
          data-testid="detail-ackerzahl"
        />
      </UFormField>
    </div>
    <UFormField
      :label="t('app.fertiliserReport.note')"
      size="sm"
    >
      <UTextarea
        v-model="draft.note"
        :rows="1"
        autoresize
        class="w-full"
        :placeholder="t('app.fertiliserReport.notePlaceholder')"
        data-testid="detail-note"
      />
    </UFormField>
    <div class="flex items-center justify-between gap-2">
      <!-- Irrigation is stated once for the whole Farm and Harvest Year. -->
      <ULink
        v-if="row.missing.some(m => m.what === 'irrigation_unstated' || m.what === 'oepul16_factor')"
        :to="localePath('/app/farm')"
        class="text-xs underline decoration-dotted hover:text-primary"
      >
        {{ t('app.fertiliserReport.fix.settings') }}
      </ULink>
      <span v-else />
      <UButton
        type="submit"
        size="xs"
        :loading="busy"
        :label="t('app.tasks.save')"
        data-testid="detail-save"
      />
    </div>
  </form>
</template>
