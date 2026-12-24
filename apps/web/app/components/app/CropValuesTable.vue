<script setup lang="ts">
import type { Schemas } from '@cropstar/api-client'
import { shortSource } from '~/utils/sources'

// Crop Values per crop and variety: the reference value with its source unless the Farm
// states its own; a variety without its own follows the crop.
const props = defineProps<{ farmId: string, canWrite: boolean }>()

type Crop = Schemas['CropValuesOut']
type Own = Schemas['OwnValuesOut']
type Field = keyof Own

interface Column { field: Field, label: string, min: number, max: number, integer?: boolean }

const { t, locale } = useI18n()
const api = useApi()
const toast = useToast()

const COLUMNS = computed<Column[]>(() => [
  { field: 'break_years', label: t('app.cropValues.break'), min: 0, max: 30, integer: true },
  { field: 'n_effect_kg_ha', label: t('app.cropValues.nEffect'), min: 0, max: 300 },
  { field: 'gross_margin_eur_ha', label: t('app.cropValues.margin'), min: -10000, max: 100000 }
])

const { data: crops } = useAsyncData(
  () => `crop-values-${props.farmId}`,
  async () => (await api.GET('/api/farms/{farm_id}/crop-values', { params: { path: { farm_id: props.farmId } } })).data ?? []
)

const showAll = ref(false)
const stated = (own: Own) => Object.values(own).some(v => v !== null)
const shown = computed(() => (crops.value ?? []).filter(c =>
  showAll.value || c.grown || c.seeds.length || stated(c.own)))

const number = (value: number) => new Intl.NumberFormat(locale.value === 'en' ? 'en-GB' : 'de-AT', { maximumFractionDigits: 2 }).format(value)
const span = (min: number | null, max: number | null) => min === null || max === null ? null : min === max ? number(min) : `${number(min)}–${number(max)}`

/** The reference value of a column, null where no source gives one. */
function reference(crop: Crop, field: Field): string | null {
  const r = crop.reference
  if (field === 'break_years') return span(r.break_min, r.break_max)
  if (field === 'n_effect_kg_ha') return span(r.n_min, r.n_max)
  if (field === 'gross_margin_eur_ha') return r.margin === null ? null : number(r.margin)
  return null
}

function sourceTitle(crop: Crop, field: Field): string | undefined {
  const r = crop.reference
  const source = field === 'break_years' ? r.break_source : field === 'n_effect_kg_ha' ? r.n_source : field === 'gross_margin_eur_ha' ? r.margin_source : null
  return source ? shortSource(source) : undefined
}

/** What an empty cell of the crop row shows: the reference, else that there is none. */
function inherited(crop: Crop, field: Field): string {
  return reference(crop, field) ?? t('app.cropValues.unknown')
}

/** What an empty cell of a variety shows: the crop's value, own or reference. */
function fromCrop(crop: Crop, field: Field): string {
  const own = crop.own[field]
  return own === null ? inherited(crop, field) : number(own)
}

async function save(crop: Crop, seedId: string | null, current: Own, field: Field, value: number | null): Promise<boolean> {
  const { data } = await api.PUT('/api/farms/{farm_id}/crop-values/{key}', {
    params: { path: { farm_id: props.farmId, key: crop.key } },
    body: { ...current, [field]: value, seed_id: seedId }
  })
  if (!data) {
    toast.add({ title: t('app.inlineEdit.failed'), color: 'error', icon: 'i-lucide-circle-alert' })
    return false
  }
  crops.value = (crops.value ?? []).map(c => c.key === data.key ? data : c)
  return true
}

const name = (crop: Crop) => (locale.value === 'en' && crop.name_en) || crop.name_de
</script>

<template>
  <section data-testid="crop-values">
    <div class="mb-2 flex flex-wrap items-center justify-between gap-2">
      <h2 class="text-lg font-semibold text-highlighted">
        {{ t('app.cropValues.title') }}
      </h2>
      <USwitch
        v-model="showAll"
        :label="t('app.cropValues.showAll')"
        data-testid="crop-values-all"
      />
    </div>
    <p class="mb-2 text-sm text-muted">
      {{ t('app.cropValues.lead') }}
    </p>
    <div class="overflow-x-auto rounded-lg border border-default">
      <table class="w-full text-sm">
        <thead class="bg-elevated/50 text-left text-muted">
          <tr>
            <th class="p-2 font-medium">
              {{ t('app.cropValues.crop') }}
            </th>
            <th
              v-for="column in COLUMNS"
              :key="column.field"
              class="p-2 text-right font-medium"
            >
              {{ column.label }}
            </th>
          </tr>
        </thead>
        <tbody>
          <template
            v-for="crop in shown"
            :key="crop.key"
          >
            <tr
              class="border-t border-default"
              data-testid="crop-value-row"
              :data-crop="crop.key"
            >
              <th class="p-2 text-left font-medium text-highlighted">
                {{ name(crop) }}
              </th>
              <td
                v-for="column in COLUMNS"
                :key="column.field"
                class="p-2 text-right"
                :class="crop.own[column.field] === null ? 'text-muted' : 'font-semibold text-highlighted'"
                :title="crop.own[column.field] === null ? sourceTitle(crop, column.field) : t('app.cropValues.own')"
                :data-testid="`crop-${column.field}`"
              >
                <AppInlineNumber
                  :value="crop.own[column.field]"
                  :display="crop.own[column.field] === null ? inherited(crop, column.field) : number(crop.own[column.field]!)"
                  :editable="canWrite"
                  :label="`${name(crop)}: ${column.label}`"
                  :min="column.min"
                  :max="column.max"
                  :integer="column.integer"
                  :save="value => save(crop, null, crop.own, column.field, value)"
                />
              </td>
            </tr>
            <tr
              v-for="seed in crop.seeds"
              :key="seed.seed_id"
              class="border-t border-default/50"
              data-testid="seed-value-row"
            >
              <th class="p-2 pl-6 text-left font-normal text-muted">
                {{ seed.variety || seed.name }}
              </th>
              <td
                v-for="column in COLUMNS"
                :key="column.field"
                class="p-2 text-right"
                :class="seed.own[column.field] === null ? 'text-dimmed' : 'font-semibold text-highlighted'"
                :title="seed.own[column.field] === null ? t('app.cropValues.fromCrop') : t('app.cropValues.own')"
              >
                <AppInlineNumber
                  :value="seed.own[column.field]"
                  :display="seed.own[column.field] === null ? fromCrop(crop, column.field) : number(seed.own[column.field]!)"
                  :editable="canWrite"
                  :label="`${seed.variety || seed.name}: ${column.label}`"
                  :min="column.min"
                  :max="column.max"
                  :integer="column.integer"
                  :save="value => save(crop, seed.seed_id, seed.own, column.field, value)"
                />
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>
    <p
      v-if="!shown.length"
      class="mt-2 text-sm text-muted"
    >
      {{ t('app.cropValues.empty') }}
    </p>
    <p class="mt-2 text-xs text-muted">
      {{ t('app.cropValues.sources') }}
    </p>
  </section>
</template>
