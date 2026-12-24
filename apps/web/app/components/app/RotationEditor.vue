<script setup lang="ts">
import type { Schemas } from '@cropstar/api-client'
import { shortSource } from '~/utils/sources'

// A Standard Rotation built year by year: three crops to choose from the Farm's habit, their
// Crop Values and the notes this choice would raise. Ordered by habit only, never by value.
const props = defineProps<{
  farmId: string
  name: string
  codes: string[]
  landUses: { code: string, name: string }[]
  busy: boolean
}>()

const emit = defineEmits<{ save: [name: string, codes: string[]], cancel: [] }>()

type Candidate = Schemas['CandidateOut']
type Note = Candidate['notes'][number]
type Source = Schemas['NoteSource']

const { t, locale } = useI18n()
const api = useApi()
const toast = useToast()

const MAX_YEARS = 20
const PER_PAGE = 3

const rotationName = ref(props.name)
const steps = ref([...props.codes])
// The year being chosen: an index of `steps`, or one past the last to add a year.
const position = ref(steps.value.length)
const includeNew = ref(false)
const page = ref(0)

const insight = ref<Schemas['InsightOut'] | null>(null)
const loading = ref(false)
let request = 0

async function load() {
  const current = ++request
  loading.value = true
  const { data } = await api.POST('/api/farms/{farm_id}/standard-rotations/insight', {
    params: { path: { farm_id: props.farmId } },
    body: { land_use_codes: steps.value, position: position.value, include_new: includeNew.value }
  })
  if (current !== request) return
  loading.value = false
  if (!data) {
    toast.add({ title: t('app.errors.unknown'), color: 'error', icon: 'i-lucide-circle-alert' })
    return
  }
  insight.value = data
}
watch([steps, position, includeNew], () => {
  page.value = 0
  load()
}, { immediate: true })

const pages = computed(() => Math.ceil((insight.value?.candidates.length ?? 0) / PER_PAGE))
const cards = computed(() => (insight.value?.candidates ?? []).slice(page.value * PER_PAGE, (page.value + 1) * PER_PAGE))
const nextPage = () => {
  if (pages.value > 1) page.value = (page.value + 1) % pages.value
}
const full = computed(() => position.value >= MAX_YEARS)

const nameOf = (code: string) => {
  const found = props.landUses.find(l => l.code === code)
  return found ? landUseLabel(found.name) : code
}
const searchItems = computed(() => props.landUses
  .map(l => ({ label: landUseLabel(l.name), suffix: l.code, value: l.code }))
  .sort((a, b) => a.label.localeCompare(b.label, 'de')))
const searched = ref<string | undefined>(undefined)

function pick(code: string) {
  if (full.value) return
  const next = [...steps.value]
  next[position.value] = code
  steps.value = next
  position.value = next.length
}

watch(searched, (code) => {
  if (!code) return
  pick(code)
  searched.value = undefined
})

function removeAt(index: number) {
  steps.value = steps.value.filter((_, i) => i !== index)
  position.value = steps.value.length
}

function move(index: number, by: number) {
  const next = [...steps.value]
  const [code] = next.splice(index, 1)
  next.splice(index + by, 0, code!)
  steps.value = next
  position.value = index + by
}

// Keys 1–3 take a card, "n" shows other ones, unless something is being typed.
function onKeydown(event: KeyboardEvent) {
  if (event.ctrlKey || event.metaKey || event.altKey) return
  const target = event.target as HTMLElement | null
  if (target?.closest('input, textarea, [role="combobox"], [role="listbox"]')) return
  const index = ['1', '2', '3'].indexOf(event.key)
  const card = cards.value[index]
  if (card && !loading.value) pick(card.code)
  else if (event.key === 'n') nextPage()
  else return
  event.preventDefault()
}
onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))

const number = (value: number) => new Intl.NumberFormat(locale.value === 'en' ? 'en-GB' : 'de-AT', { maximumFractionDigits: 0 }).format(value)
const nitrogen = (facts: Candidate['facts']) => {
  if (facts.n_min === null || facts.n_max === null) return t('app.rotations.editor.unknown')
  const span = facts.n_min === facts.n_max ? number(facts.n_min) : `${number(facts.n_min)}–${number(facts.n_max)}`
  return `${span} kg N/ha`
}
const margin = (value: number | null) => value === null ? t('app.rotations.editor.unknown') : `${number(value)} €/ha`
const sourceTitle = (source: Source | null) => source ? shortSource(source) : undefined

function reasonText(reason: Candidate['reason']): string {
  if (reason.kind === 'followed') return t('app.rotations.editor.followed', { after: landUseLabel(reason.after_name), count: reason.count })
  if (reason.kind === 'grown') return t('app.rotations.editor.grown', { count: reason.years }, reason.years)
  return t('app.rotations.editor.new')
}

function noteText(note: Note): string {
  const en = locale.value === 'en'
  if (note.kind === 'rotation_note') return (en && note.text_en) || note.text_de
  const years = note.min_years_between === note.max_years_between ? note.min_years_between : `${note.min_years_between}–${note.max_years_between}`
  return t('app.rotations.editor.break', {
    name: (en && note.name_en) || note.name_de,
    years,
    between: note.between
  })
}

const rotationNotes = computed(() => (insight.value?.years ?? []).flatMap((year, index) =>
  year.notes.map(note => ({ index, name: landUseLabel(year.name), note }))))

// Every source behind a figure or note on screen, once.
const sources = computed(() => {
  const all = [...insight.value?.candidates ?? [], ...insight.value?.years ?? []].flatMap(item => [
    item.facts.n_source,
    item.facts.margin_source,
    ...item.notes.map(note => note.source)
  ])
  return [...new Map(all.flatMap(s => s && !s.own ? [[s.citation, s] as const] : [])).values()]
})

const problem = computed(() => {
  if (!rotationName.value.trim()) return 'name'
  if (!steps.value.length) return 'empty'
  return null
})
</script>

<template>
  <div
    class="space-y-4 rounded-lg border border-default p-3"
    data-testid="rotation-form"
  >
    <div class="flex flex-wrap items-end justify-between gap-3">
      <UFormField :label="t('app.rotations.name')">
        <UInput
          v-model="rotationName"
          maxlength="100"
          class="w-64"
          data-testid="rotation-name"
        />
      </UFormField>
      <USwitch
        v-model="includeNew"
        :label="t('app.rotations.editor.includeNew')"
        data-testid="include-new"
      />
    </div>

    <ol
      class="flex flex-wrap items-center gap-1 text-sm"
      data-testid="rotation-years"
    >
      <li
        v-for="(code, index) in steps"
        :key="`${index}-${code}`"
        class="flex items-center gap-1"
      >
        <button
          type="button"
          class="rounded-md border px-2 py-1 text-left transition-colors hover:bg-elevated"
          :class="position === index ? 'border-primary ring-1 ring-primary' : 'border-default'"
          :aria-pressed="position === index"
          data-testid="rotation-step"
          @click="position = index"
        >
          <span class="mr-1 tabular-nums text-muted">{{ index + 1 }}</span>{{ nameOf(code) }}
          <span
            v-if="insight?.years[index]?.notes.length"
            class="ml-1 inline-block size-1.5 rounded-full bg-(--ui-text-dimmed)"
          />
        </button>
        <UIcon
          name="i-lucide-arrow-right"
          class="size-3 text-dimmed"
        />
      </li>
      <li>
        <button
          type="button"
          class="rounded-md border border-dashed px-2 py-1 text-muted hover:bg-elevated disabled:opacity-40"
          :class="position === steps.length ? 'border-primary ring-1 ring-primary' : 'border-accented'"
          :disabled="steps.length >= MAX_YEARS"
          data-testid="rotation-next-year"
          @click="position = steps.length"
        >
          {{ t('app.rotations.editor.year', { n: steps.length + 1 }) }} …
        </button>
      </li>
      <li class="text-dimmed">
        ↺
      </li>
    </ol>

    <div
      v-if="position < steps.length"
      class="flex flex-wrap items-center gap-1 text-sm"
    >
      <span class="text-muted">{{ t('app.rotations.editor.replacing', { n: position + 1 }) }}</span>
      <UButton
        size="xs"
        color="neutral"
        variant="ghost"
        icon="i-lucide-arrow-left"
        :disabled="position === 0"
        :aria-label="t('app.rotations.up')"
        @click="move(position, -1)"
      />
      <UButton
        size="xs"
        color="neutral"
        variant="ghost"
        icon="i-lucide-arrow-right"
        :disabled="position === steps.length - 1"
        :aria-label="t('app.rotations.down')"
        @click="move(position, 1)"
      />
      <UButton
        size="xs"
        color="neutral"
        variant="ghost"
        icon="i-lucide-trash-2"
        :label="t('app.rotations.removeStep')"
        data-testid="rotation-remove"
        @click="removeAt(position)"
      />
    </div>

    <template v-if="!full">
      <div
        v-if="cards.length"
        class="grid gap-2 sm:grid-cols-3"
        data-testid="crop-cards"
      >
        <button
          v-for="(card, index) in cards"
          :key="card.code"
          type="button"
          class="flex flex-col gap-1 rounded-lg border border-default p-3 text-left text-sm transition-colors hover:border-primary hover:bg-elevated disabled:opacity-50"
          :disabled="loading"
          data-testid="crop-card"
          @click="pick(card.code)"
        >
          <span class="flex items-baseline justify-between gap-2">
            <span class="font-medium text-highlighted">{{ landUseLabel(card.name) }}</span>
            <kbd class="text-xs text-dimmed">{{ index + 1 }}</kbd>
          </span>
          <span class="text-xs text-muted">{{ reasonText(card.reason) }}</span>
          <dl class="grid grid-cols-[auto_1fr] gap-x-2 text-xs tabular-nums">
            <dt class="text-muted">
              {{ t('app.rotations.editor.nEffect') }}
            </dt>
            <dd :title="sourceTitle(card.facts.n_source)">
              {{ nitrogen(card.facts) }}
              <span v-if="card.facts.n_source?.own">({{ t('app.rotations.editor.own') }})</span>
            </dd>
            <dt class="text-muted">
              {{ t('app.rotations.editor.margin') }}
            </dt>
            <dd :title="sourceTitle(card.facts.margin_source)">
              {{ margin(card.facts.margin) }}
              <span v-if="card.facts.margin_source?.own">({{ t('app.rotations.editor.own') }})</span>
            </dd>
          </dl>
          <span
            v-for="(note, n) in card.notes"
            :key="n"
            class="text-xs text-muted"
            :title="sourceTitle(note.source)"
            data-testid="card-note"
          >• {{ noteText(note) }}</span>
        </button>
      </div>
      <p
        v-else-if="!loading"
        class="text-sm text-muted"
      >
        {{ t('app.rotations.editor.noCards') }}
      </p>

      <div class="flex flex-wrap items-center gap-2">
        <UButton
          size="sm"
          color="neutral"
          variant="outline"
          icon="i-lucide-refresh-cw"
          :label="t('app.rotations.editor.more')"
          :disabled="pages < 2"
          data-testid="more-cards"
          @click="nextPage"
        />
        <USelectMenu
          v-model="searched"
          :items="searchItems"
          value-key="value"
          :placeholder="t('app.rotations.addStep')"
          :search-input="{ placeholder: t('app.rotations.search') }"
          class="w-full max-w-xs"
          data-testid="rotation-add-step"
        />
        <span class="text-xs text-dimmed">{{ t('app.rotations.editor.keys') }}</span>
      </div>
    </template>

    <div
      v-if="steps.length"
      class="space-y-1 border-t border-default pt-3 text-sm"
      data-testid="rotation-summary"
    >
      <p>
        <span class="text-muted">{{ t('app.rotations.editor.averageMargin') }}</span>
        <span class="ml-1 font-medium tabular-nums">{{ margin(insight?.margin.average ?? null) }}</span>
        <span class="ml-1 text-xs text-muted">({{ t('app.rotations.editor.covered', { known: insight?.margin.known ?? 0, count: insight?.margin.count ?? 0 }) }})</span>
      </p>
      <p
        v-for="(item, n) in rotationNotes"
        :key="n"
        class="text-xs text-muted"
        :title="sourceTitle(item.note.source)"
      >
        {{ t('app.rotations.editor.year', { n: item.index + 1 }) }} {{ item.name }}: {{ noteText(item.note) }}
      </p>
    </div>

    <details
      v-if="sources.length"
      class="text-xs text-muted"
    >
      <summary class="cursor-pointer">
        {{ t('app.rotations.editor.sources') }}
      </summary>
      <ul class="mt-1 space-y-0.5">
        <li
          v-for="source in sources"
          :key="source.citation"
        >
          <span class="font-medium">{{ source.short }}</span>
          ·
          <a
            :href="source.url"
            target="_blank"
            rel="noopener"
            class="underline decoration-dotted"
          >{{ source.citation }}</a>
        </li>
      </ul>
    </details>

    <div class="flex flex-wrap items-center gap-2">
      <UButton
        size="sm"
        :loading="busy"
        :disabled="problem !== null"
        :label="t('app.tasks.save')"
        data-testid="save-rotation"
        @click="emit('save', rotationName.trim(), steps)"
      />
      <UButton
        size="sm"
        color="neutral"
        variant="ghost"
        :label="t('app.rotations.cancel')"
        @click="emit('cancel')"
      />
      <span
        v-if="problem"
        class="text-sm text-muted"
      >{{ t(`app.rotations.problems.${problem}`) }}</span>
    </div>
  </div>
</template>
