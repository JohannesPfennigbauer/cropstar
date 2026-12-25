<script setup lang="ts">
import type { Schemas } from '@cropstar/api-client'

definePageMeta({ layout: 'app' })

type FarmInput = Schemas['FarmInputOut']
type Kind = Schemas['FarmInputKind']

const { t } = useI18n()
const api = useApi()
const localePath = useLocalePath()
const { farm, membership } = useAuth()
const { decimal, day } = useFormat()

useSeoMeta({ title: () => t('app.farmInputs.title') })

const canWrite = computed(() => membership.value?.role === 'admin' || membership.value?.role === 'worker')
const showArchived = ref(false)
const route = useRoute()
// Fertilisers without category cannot be counted in the fertiliser report.
const onlyUncategorised = ref(route.query.uncategorised === '1')

const { data: inputs, refresh } = await useAsyncData('farm-inputs', async () => {
  if (!farm.value) return []
  return (await api.GET('/api/farms/{farm_id}/farm-inputs', {
    params: { path: { farm_id: farm.value.id } }
  })).data ?? []
}, { watch: [() => farm.value?.id] })

const archivedCount = computed(() => (inputs.value ?? []).filter(i => i.archived_at).length)
const uncategorised = (i: FarmInput) => i.kind === 'fertiliser' && i.category === null && !i.archived_at
const uncategorisedCount = computed(() => (inputs.value ?? []).filter(uncategorised).length)
const listed = (kind: Kind) => (inputs.value ?? []).filter(i => i.kind === kind
  && (showArchived.value || !i.archived_at)
  && (!onlyUncategorised.value || uncategorised(i)))
// Seeds stand in the crops table, below their crop.
const sections = computed(() => [
  { kind: 'fertiliser' as const, items: listed('fertiliser') },
  ...(onlyUncategorised.value
    ? []
    : [{ kind: 'seed' as const, items: listed('seed') }, { kind: 'other' as const, items: listed('other') }])
])

const editing = ref<FarmInput | null>(null)
const preset = ref<{ kind: Kind, land_use_code?: string }>()
const editorOpen = ref(false)
function openEditor(input: FarmInput | null, start?: { kind: Kind, land_use_code?: string }) {
  editing.value = input
  preset.value = start
  editorOpen.value = true
}

const cropsTable = ref<{ refresh: () => Promise<void> }[] | null>(null)
async function onChanged() {
  await refresh()
  await cropsTable.value?.[0]?.refresh()
}

/** E.g. "je m³: 4,2 kg N (2,4 jahreswirksam) · 1,6 kg P₂O₅ · 5,5 kg K₂O · 7,5 % TM". */
function contents(input: FarmInput): string {
  if (!input.unit) return ''
  const parts: string[] = []
  if (input.total_n !== null) {
    const available = input.available_n !== null ? ` ${t('app.farmInputs.availableShort', { n: decimal(input.available_n) })}` : ''
    parts.push(`${decimal(input.total_n)} kg N${available}`)
  }
  else if (input.available_n !== null) {
    parts.push(t('app.farmInputs.availableOnly', { n: decimal(input.available_n) }))
  }
  if (input.p2o5 !== null) parts.push(`${decimal(input.p2o5)} kg P₂O₅`)
  if (input.k2o !== null) parts.push(`${decimal(input.k2o)} kg K₂O`)
  if (input.dry_matter_percent !== null) parts.push(`${decimal(input.dry_matter_percent)} % TM`)
  if (!parts.length) return ''
  return `${t('app.farmInputs.per', { unit: t(`app.farmInputs.unitsShort.${input.unit}`) })}: ${parts.join(' · ')}`
}

function source(input: FarmInput): string {
  if (!input.value_source) return ''
  const kind = t(`app.farmInputs.sources.${input.value_source}`)
  const when = input.analysed_on ? ` ${day(input.analysed_on)}` : ''
  return [`${kind}${when}`, input.source_reference].filter(Boolean).join(' · ')
}

function originLine(input: FarmInput): string {
  if (!input.origin) return ''
  return [t(`app.farmInputs.origins.${input.origin}`), input.origin_partner, input.origin_contract]
    .filter(Boolean).join(' · ')
}
</script>

<template>
  <div class="mx-auto max-w-4xl space-y-6">
    <div>
      <ULink
        :to="localePath('/app/farm')"
        class="inline-flex items-center gap-1 text-sm text-muted hover:text-highlighted"
      >
        <UIcon
          name="i-lucide-arrow-left"
          class="size-4"
        />
        {{ t('app.farm.title') }}
      </ULink>
      <div class="mt-2 flex flex-wrap items-center justify-between gap-3">
        <h1 class="flex items-center gap-1.5 text-2xl font-semibold text-highlighted">
          {{ t('app.farmInputs.title') }}
          <AppInfoHint :text="t('app.farmInputs.lead')" />
        </h1>
        <UButton
          v-if="canWrite"
          icon="i-lucide-plus"
          :label="t('app.farmInputs.new')"
          data-testid="new-input"
          @click="openEditor(null)"
        />
      </div>
      <UButton
        v-if="uncategorisedCount || onlyUncategorised"
        class="mt-2"
        size="sm"
        :color="onlyUncategorised ? 'primary' : 'warning'"
        :variant="onlyUncategorised ? 'solid' : 'subtle'"
        icon="i-lucide-filter"
        :label="onlyUncategorised ? t('app.farmInputs.showAll') : t('app.farmInputs.onlyUncategorised', { n: uncategorisedCount })"
        data-testid="filter-uncategorised"
        @click="onlyUncategorised = !onlyUncategorised"
      />
    </div>

    <template
      v-for="section in sections"
      :key="section.kind"
    >
      <AppCropsTable
        v-if="section.kind === 'seed' && farm"
        ref="cropsTable"
        :farm-id="farm.id"
        :can-write="canWrite"
        :seeds="section.items"
        @open="openEditor($event)"
        @add="openEditor(null, { kind: 'seed', land_use_code: $event })"
      />
      <section v-else-if="section.kind !== 'seed'">
        <h2 class="mb-2 text-lg font-semibold text-highlighted">
          {{ t(`app.farmInputs.kindsPlural.${section.kind}`) }}
        </h2>
        <ul
          v-if="section.items.length"
          class="divide-y divide-default rounded-lg border border-default"
        >
          <li
            v-for="input in section.items"
            :key="input.id"
          >
            <button
              type="button"
              class="flex w-full flex-col gap-0.5 p-3 text-left text-sm transition-colors hover:bg-elevated"
              :class="{ 'opacity-60': input.archived_at }"
              data-testid="input-row"
              @click="openEditor(input)"
            >
              <span class="flex items-center gap-2 font-medium text-highlighted">
                {{ input.name }}
                <UBadge
                  v-if="input.archived_at"
                  color="neutral"
                  variant="subtle"
                  size="sm"
                >
                  {{ t('app.farmInputs.archived') }}
                </UBadge>
              </span>
              <span
                v-if="input.kind === 'fertiliser' && contents(input)"
                class="text-toned tabular-nums"
              >{{ contents(input) }}</span>
              <span
                v-if="input.kind === 'fertiliser' && source(input)"
                class="flex items-center gap-1 text-xs text-muted"
              >
                <UIcon
                  name="i-lucide-book-open"
                  class="size-3.5 shrink-0"
                />
                {{ source(input) }}
              </span>
              <span
                v-if="input.kind === 'fertiliser' && originLine(input)"
                class="flex items-center gap-1 text-xs text-muted"
              >
                <UIcon
                  name="i-lucide-truck"
                  class="size-3.5 shrink-0"
                />
                {{ originLine(input) }}
              </span>
              <span
                v-if="input.note"
                class="text-xs text-muted"
              >{{ input.note }}</span>
            </button>
          </li>
        </ul>
        <p
          v-else
          class="text-sm text-muted"
        >
          {{ t(`app.farmInputs.empty.${section.kind}`) }}
        </p>
      </section>
    </template>

    <UButton
      v-if="archivedCount"
      color="neutral"
      variant="link"
      size="sm"
      :icon="showArchived ? 'i-lucide-eye-off' : 'i-lucide-archive'"
      :label="showArchived ? t('app.farmInputs.hideArchived') : t('app.farmInputs.showArchived', archivedCount)"
      @click="showArchived = !showArchived"
    />

    <AppFarmInputEditor
      v-if="farm"
      v-model:open="editorOpen"
      :farm-id="farm.id"
      :input="editing"
      :preset="preset"
      :can-write="canWrite"
      @changed="onChanged"
    />
  </div>
</template>
