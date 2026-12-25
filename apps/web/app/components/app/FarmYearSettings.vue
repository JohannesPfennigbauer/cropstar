<script setup lang="ts">
import type { Schemas } from '@cropstar/api-client'

/**
 * The Farm Year Settings of the Harvest Year chosen in the header: what decides which
 * fertilisation rules apply. Admins change them; a new year starts as a copy of the last.
 */
const props = defineProps<{ farmId: string, canEdit: boolean }>()

const { t } = useI18n()
const api = useApi()
const toast = useToast()
const { selected: year, lockOf } = useHarvestYear()

type Settings = Schemas['FarmYearSettingsOut']
type Tri = 'yes' | 'no' | 'unset'

// The ÖPUL measures a Bio arable farm may state, in the order of the Sonderrichtlinie.
const MEASURES = ['1A', '1B', '1C', '2', '6', '7', '8', '9', '16', '18', '19', '24'] as const
const TRI_FIELDS = ['organic', 'keeps_animals', 'irrigates', 'n_consuming_rotation'] as const

const { data: settings, refresh } = useAsyncData(
  () => `farm-year-settings-${props.farmId}-${year.value}`,
  async () => {
    if (year.value === null) return null
    return (await api.GET('/api/farms/{farm_id}/harvest-years/{year}/settings', {
      params: { path: { farm_id: props.farmId, year: year.value } }
    })).data ?? null
  },
  { watch: [year, () => props.farmId] }
)

const locked = computed(() => lockOf(year.value) !== null)
const editable = computed(() => props.canEdit && !locked.value)

const state = reactive({
  organic: 'unset' as Tri,
  keeps_animals: 'unset' as Tri,
  irrigates: 'unset' as Tri,
  n_consuming_rotation: 'unset' as Tri,
  oepul_measures: [] as string[],
  oepul16_factor: '0.80' as '0.80' | '0.60',
  seat_kg_number: ''
})

function tri(value: boolean | null | undefined): Tri {
  return value === null || value === undefined ? 'unset' : value ? 'yes' : 'no'
}

watch(settings, (value: Settings | null | undefined) => {
  if (!value) return
  for (const name of TRI_FIELDS) state[name] = tri(value[name])
  state.oepul_measures = [...(value.oepul_measures ?? [])]
  state.oepul16_factor = Number(value.oepul16_factor ?? 0.8) === 0.6 ? '0.60' : '0.80'
  state.seat_kg_number = value.seat_kg_number?.toString() ?? ''
}, { immediate: true })

const triItems = computed(() => [
  { label: t('app.farmSettings.yes'), value: 'yes' },
  { label: t('app.farmSettings.no'), value: 'no' },
  { label: t('app.farmSettings.unset'), value: 'unset' }
])
const factorItems = computed(() => [
  { label: t('app.farmSettings.factorDry'), value: '0.80' },
  { label: t('app.farmSettings.factorOther'), value: '0.60' }
])

function toBool(value: Tri): boolean | null {
  return value === 'unset' ? null : value === 'yes'
}

const busy = ref(false)
async function save() {
  if (year.value === null) return
  const seat = state.seat_kg_number.trim()
  if (seat && !/^\d{1,5}$/.test(seat)) {
    toast.add({ title: t('app.farmSettings.invalidKg'), color: 'error', icon: 'i-lucide-circle-alert' })
    return
  }
  busy.value = true
  const { data } = await api.PUT('/api/farms/{farm_id}/harvest-years/{year}/settings', {
    params: { path: { farm_id: props.farmId, year: year.value } },
    body: {
      organic: toBool(state.organic),
      keeps_animals: toBool(state.keeps_animals),
      irrigates: toBool(state.irrigates),
      n_consuming_rotation: toBool(state.n_consuming_rotation),
      oepul_measures: state.oepul_measures,
      oepul16_factor: state.oepul_measures.includes('16') ? state.oepul16_factor : null,
      seat_kg_number: seat ? Number(seat) : null
    }
  })
  busy.value = false
  if (!data) {
    toast.add({ title: t('app.inlineEdit.failed'), color: 'error', icon: 'i-lucide-circle-alert' })
    return
  }
  toast.add({ title: t('app.farmSettings.saved', { year: year.value }), color: 'success', icon: 'i-lucide-check' })
  await refresh()
}
</script>

<template>
  <UCard data-testid="farm-year-settings">
    <AppCardHeader
      :title="t('app.farmSettings.title', { year: year ?? '' })"
      :hint="t('app.farmSettings.lead')"
    />
    <p
      v-if="settings?.copied_from_year"
      class="mb-3 text-xs text-muted"
      data-testid="farm-settings-copied"
    >
      {{ t('app.farmSettings.copied', { year: settings.copied_from_year }) }}
    </p>
    <p
      v-if="year === null"
      class="text-sm text-muted"
    >
      {{ t('app.farmSettings.noYear') }}
    </p>
    <form
      v-else
      class="space-y-3"
      @submit.prevent="save"
    >
      <fieldset
        :disabled="!editable"
        class="space-y-3"
      >
        <div class="grid grid-cols-2 gap-3">
          <UFormField
            v-for="name in TRI_FIELDS"
            :key="name"
            :label="t(`app.farmSettings.fields.${name}`)"
            size="sm"
          >
            <template #hint>
              <AppInfoHint :text="t(`app.farmSettings.help.${name}`)" />
            </template>
            <USelect
              v-model="state[name]"
              :items="triItems"
              class="w-full"
              :data-testid="`farm-setting-${name}`"
            />
          </UFormField>
        </div>
        <UFormField
          :label="t('app.farmSettings.fields.oepul_measures')"
          size="sm"
        >
          <template #hint>
            <AppInfoHint :text="t('app.farmSettings.help.oepul_measures')" />
          </template>
          <UCheckboxGroup
            v-model="state.oepul_measures"
            orientation="horizontal"
            :items="MEASURES.map(m => ({ label: t(`app.farmSettings.measures.${m}`), value: m }))"
            class="flex-wrap"
            :ui="{ fieldset: 'flex flex-wrap gap-x-4 gap-y-1' }"
            data-testid="farm-setting-measures"
          />
        </UFormField>
        <div class="grid grid-cols-2 gap-3">
          <UFormField
            v-if="state.oepul_measures.includes('16')"
            :label="t('app.farmSettings.fields.oepul16_factor')"
            size="sm"
          >
            <template #hint>
              <AppInfoHint :text="t('app.farmSettings.help.oepul16_factor')" />
            </template>
            <USelect
              v-model="state.oepul16_factor"
              :items="factorItems"
              class="w-full"
            />
          </UFormField>
          <UFormField
            :label="t('app.farmSettings.fields.seat_kg_number')"
            size="sm"
          >
            <template #hint>
              <AppInfoHint :text="t('app.farmSettings.help.seat_kg_number')" />
            </template>
            <UInput
              v-model="state.seat_kg_number"
              inputmode="numeric"
              maxlength="5"
              class="w-full"
            />
          </UFormField>
        </div>
      </fieldset>
      <AppLockNotice :year="year" />
      <UButton
        v-if="editable"
        type="submit"
        size="sm"
        :loading="busy"
        :label="t('app.tasks.save')"
        data-testid="save-farm-settings"
      />
    </form>
  </UCard>
</template>
