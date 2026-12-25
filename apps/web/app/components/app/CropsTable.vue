<script setup lang="ts">
import type { Schemas } from '@cropstar/api-client'
import { shortSource } from '~/utils/sources'

// Crops and their seed varieties in one table: Crop Values per crop, the reference value with its
// source unless the Farm states its own; a variety without its own follows the crop.
const props = defineProps<{
  farmId: string
  canWrite: boolean
  /** The Farm's seeds as listed, to open one and to show those without crop values. */
  seeds: Schemas['FarmInputOut'][]
}>()

const emit = defineEmits<{
  open: [seed: Schemas['FarmInputOut']]
  add: [landUseCode: string | undefined]
}>()

type Crop = Schemas['CropValuesOut']
type Own = Schemas['OwnValuesOut']
type Field = keyof Own

interface Column { field: Field, label: string, min: number, max: number, integer?: boolean }

const { t, locale } = useI18n()
const api = useApi()
const toast = useToast()
const { decimal } = useFormat()

const COLUMNS = computed<Column[]>(() => [
  { field: 'break_years', label: t('app.cropValues.break'), min: 0, max: 30, integer: true },
  { field: 'n_effect_kg_ha', label: t('app.cropValues.nEffect'), min: 0, max: 300 },
  { field: 'gross_margin_eur_ha', label: t('app.cropValues.margin'), min: -10000, max: 100000 }
])

const { data: crops, refresh } = useAsyncData(
  () => `crop-values-${props.farmId}`,
  async () => (await api.GET('/api/farms/{farm_id}/crop-values', { params: { path: { farm_id: props.farmId } } })).data ?? []
)
defineExpose({ refresh })

const showAll = ref(false)
const stated = (own: Own) => Object.values(own).some(v => v !== null)
const shown = computed(() => (crops.value ?? []).filter(c =>
  showAll.value || c.grown || c.seeds.length || stated(c.own)))

const byId = computed(() => new Map(props.seeds.map(s => [s.id, s])))
// Seeds of crops without values, and archived ones, have their own rows.
const others = computed(() => {
  const listed = new Set((crops.value ?? []).flatMap(c => c.seeds.map(s => s.seed_id)))
  return props.seeds.filter(s => !listed.has(s.id))
})

const opened = ref(new Set<string>())
function toggle(key: string) {
  const next = new Set(opened.value)
  if (!next.delete(key)) next.add(key)
  opened.value = next
}
function addVariety(crop: Crop) {
  opened.value = new Set([...opened.value, crop.key])
  emit('add', crop.land_use_code ?? undefined)
}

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

/** What tells a seed apart: its input name, where the variety is shown, and the kernel weight. */
function seedDetails(seedId: string, shownName: string): string {
  const input = byId.value.get(seedId)
  if (!input) return ''
  return [
    input.name === shownName ? null : input.name,
    input.thousand_kernel_weight_g !== null ? t('app.farmInputs.tkw', { g: decimal(input.thousand_kernel_weight_g) }) : null
  ].filter(Boolean).join(' · ')
}

function open(seedId: string) {
  const input = byId.value.get(seedId)
  if (input) emit('open', input)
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
      <h2 class="flex items-center gap-1 text-lg font-semibold text-highlighted">
        {{ t('app.cropValues.title') }}
        <AppInfoHint :text="t('app.cropValues.lead')" />
      </h2>
      <USwitch
        v-model="showAll"
        :label="t('app.cropValues.showAll')"
        data-testid="crop-values-all"
      />
    </div>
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
                <div class="flex items-center gap-1">
                  <button
                    v-if="crop.seeds.length"
                    type="button"
                    class="flex cursor-pointer items-center gap-1 text-left hover:text-primary"
                    :aria-expanded="opened.has(crop.key)"
                    data-testid="toggle-varieties"
                    @click="toggle(crop.key)"
                  >
                    <UIcon
                      name="i-lucide-chevron-right"
                      class="size-4 shrink-0 transition-transform"
                      :class="{ 'rotate-90': opened.has(crop.key) }"
                    />
                    {{ name(crop) }}
                    <span class="text-xs font-normal text-muted">{{ t('app.cropValues.varieties', crop.seeds.length) }}</span>
                  </button>
                  <span
                    v-else
                    class="pl-5"
                  >{{ name(crop) }}</span>
                  <UButton
                    v-if="canWrite"
                    size="xs"
                    color="neutral"
                    variant="ghost"
                    icon="i-lucide-plus"
                    :aria-label="t('app.cropValues.addVariety', { crop: name(crop) })"
                    :title="t('app.cropValues.addVariety', { crop: name(crop) })"
                    data-testid="add-variety"
                    @click="addVariety(crop)"
                  />
                </div>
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
              v-for="seed in opened.has(crop.key) ? crop.seeds : []"
              :key="seed.seed_id"
              class="border-t border-default/50 bg-elevated/20"
              data-testid="seed-value-row"
            >
              <th class="p-2 pl-9 text-left font-normal">
                <button
                  type="button"
                  class="cursor-pointer text-left text-highlighted hover:text-primary"
                  data-testid="open-seed"
                  @click="open(seed.seed_id)"
                >
                  {{ seed.variety || seed.name }}
                  <UIcon
                    name="i-lucide-pencil"
                    class="size-3 text-dimmed"
                  />
                </button>
                <span class="block text-xs text-muted">{{ seedDetails(seed.seed_id, seed.variety || seed.name) }}</span>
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
          <tr
            v-for="seed in others"
            :key="seed.id"
            class="border-t border-default"
            :class="{ 'opacity-60': seed.archived_at }"
            data-testid="seed-value-row"
          >
            <th class="p-2 pl-7 text-left font-normal">
              <button
                type="button"
                class="cursor-pointer text-left text-highlighted hover:text-primary"
                data-testid="open-seed"
                @click="emit('open', seed)"
              >
                {{ seed.name }}
                <UIcon
                  name="i-lucide-pencil"
                  class="size-3 text-dimmed"
                />
              </button>
              <span class="block text-xs text-muted">
                {{ [seed.land_use_name ? landUseLabel(seed.land_use_name) : null, seed.variety].filter(Boolean).join(' · ') }}
                <UBadge
                  v-if="seed.archived_at"
                  color="neutral"
                  variant="subtle"
                  size="sm"
                  :label="t('app.farmInputs.archived')"
                />
              </span>
            </th>
            <td
              v-for="column in COLUMNS"
              :key="column.field"
              class="p-2 text-right text-dimmed"
            >
              –
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <p
      v-if="!shown.length && !others.length"
      class="mt-2 text-sm text-muted"
    >
      {{ t('app.cropValues.empty') }}
    </p>
    <p class="mt-2 text-xs text-muted">
      {{ t('app.cropValues.sources') }}
    </p>
  </section>
</template>
