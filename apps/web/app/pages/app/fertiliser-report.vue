<script setup lang="ts">
import type { Schemas } from '@cropstar/api-client'
import { plotNumbers } from '~/utils/crop-log'
import { citationText, fixAction, GROUPS, groupOf, incompleteRows, kgN, shownColumns, uniqueMissing, wholeFarmMissing } from '~/utils/fertiliser-report'
import type { BalanceRow, Column, EditableColumn, GroupKey, MissingItem } from '~/utils/fertiliser-report'
import type { PlotFilter, PlotGroup } from '~/utils/plot-filter'
import { parseDecimal } from '~/utils/inline-edit'

definePageMeta({ layout: 'app', wide: true })

const { t, te, locale } = useI18n()
const route = useRoute()
const localePath = useLocalePath()
const router = useRouter()
const api = useApi()
const toast = useToast()
const { farm, membership } = useAuth()
const { day, decimal } = useFormat()
const { selected: year } = useHarvestYear()

useSeoMeta({ title: () => t('app.fertiliserReport.title') })

const isAdmin = computed(() => membership.value?.role === 'admin')
const canWriteInputs = computed(() => membership.value?.role === 'admin' || membership.value?.role === 'worker')

const { data: report, refresh, status } = await useAsyncData('fertiliser-report', async () => {
  if (!farm.value || year.value === null) return null
  const { data } = await api.GET('/api/farms/{farm_id}/harvest-years/{year}/fertiliser-report', {
    params: { path: { farm_id: farm.value.id, year: year.value } }
  })
  return data ?? null
}, { watch: [() => farm.value?.id, year] })

const { data: members } = await useAsyncData('fertiliser-report-members', async () => {
  if (!farm.value) return []
  return (await api.GET('/api/farms/{farm_id}/members', { params: { path: { farm_id: farm.value.id } } })).data ?? []
}, { watch: [() => farm.value?.id] })

const header = computed(() => report.value?.header ?? null)
const address = computed(() => {
  const h = header.value
  if (!h) return ''
  const town = [h.postcode, h.town].filter(Boolean).join(' ')
  return [h.street, town].filter(Boolean).join(', ')
})
const allRows = computed(() => report.value?.rows ?? [])

// The crop filter lives in the address, as on the overview: ?group=cereals&crop=WINTERROGGEN
const filter = computed<PlotFilter>({
  get: () => {
    const group = typeof route.query.group === 'string' ? route.query.group as PlotGroup : null
    const crops = ([] as unknown[]).concat(route.query.crop ?? []).filter((c): c is string => typeof c === 'string')
    return { group, crops }
  },
  set: ({ group, crops }) => {
    router.replace({ query: { ...route.query, group: group ?? undefined, crop: crops.length ? crops : undefined } })
  }
})
const filtering = computed(() => filter.value.group !== null || filter.value.crops.length > 0)
const rows = computed(() => allRows.value.filter(row => matchesFilter(row.plot, filter.value)))
const missing = computed(() => uniqueMissing(incompleteRows(rows.value)))
// The whole farm's own gaps (origin of manure, settings); not affected by the crop filter.
const farmMissing = computed(() => wholeFarmMissing(report.value?.whole_farm.missing ?? []))
const excludedApplied = computed(() => allRows.value.filter(row => row.excluded && row.applied_parts.length))
const producedOn = day(new Date().toISOString().slice(0, 10))
const locked = computed(() => report.value?.lock !== null && report.value?.lock !== undefined)

// Topics fold to their key figure; the choice lasts for the session.
const openGroups = useState<Record<GroupKey, boolean>>('fertiliser-report-groups', () => ({
  location: true,
  harvest: true,
  measure: true,
  balance: true
}))
const columns = computed(() => GROUPS.flatMap(group => shownColumns(group, openGroups.value[group.key])))
// Field.Plot, crop, area, the shown columns and the derivation toggle.
const width = computed(() => 3 + columns.value.length + 1)

// The first shown column of each topic gets a divider, so the topics read as blocks.
const groupStarts = computed(() => new Set(GROUPS.map(group => shownColumns(group, openGroups.value[group.key])[0])))
function divider(column: Column): string {
  return groupStarts.value.has(column) ? 'border-l border-default pl-3' : ''
}

function toggleGroup(key: GroupKey) {
  openGroups.value = { ...openGroups.value, [key]: !openGroups.value[key] }
}

// A printout shows every topic; the screen's folding comes back afterwards.
let beforePrint: Record<GroupKey, boolean> | null = null
function unfoldForPrint() {
  beforePrint = { ...openGroups.value }
  openGroups.value = { location: true, harvest: true, measure: true, balance: true }
}
function refoldAfterPrint() {
  if (beforePrint) openGroups.value = beforePrint
  beforePrint = null
}
onMounted(() => {
  window.addEventListener('beforeprint', unfoldForPrint)
  window.addEventListener('afterprint', refoldAfterPrint)
})
onBeforeUnmount(() => {
  window.removeEventListener('beforeprint', unfoldForPrint)
  window.removeEventListener('afterprint', refoldAfterPrint)
})

const expanded = ref(new Set<string>())
function toggle(row: BalanceRow) {
  const next = new Set(expanded.value)
  if (next.has(row.plot.id)) next.delete(row.plot.id)
  else next.add(row.plot.id)
  expanded.value = next
}

// ── Editing in place ──────────────────────────────────────────────────────

// The one cell open for editing: "<plot id>:<column>".
const editingCell = ref<string | null>(null)

/** The harvest a row's yield, moisture and crude protein are edited on: exactly one. */
function onlyHarvest(row: BalanceRow) {
  return row.harvests.length === 1 ? row.harvests[0]! : null
}

function harvestValue(row: BalanceRow, column: EditableColumn): number | null {
  const harvest = onlyHarvest(row)
  if (column === 'yield') return harvest ? harvest.yield_t_per_ha : row.yield_t_per_ha
  if (column === 'moisture') return harvest ? harvest.moisture_percent : row.moisture_percent
  return harvest ? harvest.crude_protein_percent : row.crude_protein_percent
}

function shown(value: number | null): string {
  return value === null ? '–' : decimal(value)
}

async function saveKg(row: BalanceRow, value: number | null): Promise<boolean> {
  if (!farm.value) return false
  const { data, response } = await api.PATCH('/api/farms/{farm_id}/fields/{field_id}', {
    params: { path: { farm_id: farm.value.id, field_id: row.plot.field_id } },
    body: { kg_number: value }
  })
  if (!data) {
    toast.add({ title: t(response.status === 409 ? 'app.plots.kg.locked' : 'app.inlineEdit.failed'), color: 'error', icon: 'i-lucide-circle-alert' })
    return false
  }
  await refresh()
  return true
}

const HARVEST_FIELDS = { yield: 'yield_t_per_ha', moisture: 'moisture_percent', protein: 'crude_protein_percent' } as const

async function saveHarvest(row: BalanceRow, column: 'yield' | 'moisture' | 'protein', value: number | null): Promise<boolean> {
  const harvest = onlyHarvest(row)
  if (!farm.value || !harvest) return false
  const details = {
    type: 'harvest' as const,
    product: harvest.product,
    note: harvest.note,
    yield_t_per_ha: harvest.yield_t_per_ha,
    moisture_percent: harvest.moisture_percent,
    crude_protein_percent: harvest.crude_protein_percent,
    [HARVEST_FIELDS[column]]: value
  }
  const { data } = await api.PATCH('/api/farms/{farm_id}/tasks/{task_id}/operations/{operation_id}', {
    params: { path: { farm_id: farm.value.id, task_id: harvest.task_id, operation_id: harvest.operation_id } },
    body: { actual_details: details }
  })
  if (!data) {
    toast.add({ title: t('app.inlineEdit.failed'), color: 'error', icon: 'i-lucide-circle-alert' })
    return false
  }
  await refresh()
  return true
}

// ── Fixing what is missing ────────────────────────────────────────────────

const inputOpen = ref(false)
const editingInput = ref<Schemas['FarmInputOut'] | null>(null)
const taskOpen = ref(false)
const editingTask = ref<Schemas['TaskOut'] | null>(null)
const newHarvestPlot = ref<string | null>(null)

async function openTask(taskId: string) {
  if (!farm.value) return
  const { data } = await api.GET('/api/farms/{farm_id}/tasks/{task_id}', {
    params: { path: { farm_id: farm.value.id, task_id: taskId } }
  })
  if (!data) return
  newHarvestPlot.value = null
  editingTask.value = data
  taskOpen.value = true
}

function recordHarvest(row: BalanceRow) {
  newHarvestPlot.value = row.plot.id
  editingTask.value = null
  taskOpen.value = true
}

function canEditKg() {
  return isAdmin.value && !locked.value
}

// What the Farm states on a Plot (Admins, open years only).
function canEditDetails() {
  return isAdmin.value && !locked.value
}

/** Opens or closes one cell's editor; opening a detail form starts from what is stated. */
function setCell(row: BalanceRow, column: EditableColumn, open: boolean) {
  if (open && DETAIL_CELLS.includes(column)) startDraft(row)
  editingCell.value = open ? `${row.plot.id}:${column}` : null
}

function cellIsOpen(row: BalanceRow, column: EditableColumn): boolean {
  return editingCell.value === `${row.plot.id}:${column}`
}

const AUTO = '__auto'
const draft = reactive({
  variant: AUTO,
  level: AUTO,
  reason: '',
  legume: false,
  cap: '',
  source: '',
  predecessor: AUTO,
  note: '',
  carry: '',
  coverCrop: AUTO
})

function startDraft(row: BalanceRow) {
  const d = row.details
  Object.assign(draft, {
    variant: d.crop_variant ?? AUTO,
    level: d.yield_level ?? AUTO,
    reason: d.yield_level_reason ?? '',
    legume: d.legume_cap_condition,
    cap: d.cap_kg_n_per_ha === null || d.cap_kg_n_per_ha === undefined ? '' : String(d.cap_kg_n_per_ha).replace('.', ','),
    source: d.cap_source ?? '',
    predecessor: d.predecessor_class ?? AUTO,
    note: d.fertilisation_note ?? '',
    carry: d.starting_carry === null || d.starting_carry === undefined ? '' : String(d.starting_carry).replace('.', ','),
    coverCrop: d.cover_crop_credit ?? AUTO
  })
}

type DetailsBody = Schemas['PlotFertilisation']

/** Only the fields sent change; the generated type marks defaulted fields as required. */
async function saveDetails(row: BalanceRow, body: Partial<DetailsBody>): Promise<boolean> {
  if (!farm.value) return false
  const { data, error } = await api.PATCH('/api/farms/{farm_id}/plots/{plot_id}/fertilisation', {
    params: { path: { farm_id: farm.value.id, plot_id: row.plot.id } },
    body: body as DetailsBody
  })
  if (!data) {
    const code = (error as { detail?: unknown } | undefined)?.detail
    const key = typeof code === 'string' ? `app.fertiliserReport.detailErrors.${code}` : ''
    toast.add({ title: key && te(key) ? t(key) : t('app.inlineEdit.failed'), color: 'error', icon: 'i-lucide-circle-alert' })
    return false
  }
  await refresh()
  return true
}

function saveVariant(row: BalanceRow) {
  return saveDetails(row, { crop_variant: draft.variant === AUTO ? null : draft.variant })
}

function saveLevel(row: BalanceRow) {
  const chosen = draft.level === AUTO ? null : draft.level as Schemas['YieldLevel']
  return saveDetails(row, { yield_level: chosen, yield_level_reason: chosen ? draft.reason : null })
}

function saveCap(row: BalanceRow) {
  if (row.legume_condition_applies) return saveDetails(row, { legume_cap_condition: draft.legume })
  const cap = parseDecimal(draft.cap)
  if (cap !== null && Number.isNaN(cap)) {
    toast.add({ title: t('app.fertiliserReport.detailErrors.invalid_number'), color: 'error', icon: 'i-lucide-circle-alert' })
    return Promise.resolve(false)
  }
  return saveDetails(row, { cap_kg_n_per_ha: cap, cap_source: cap === null ? null : draft.source })
}

function savePredecessor(row: BalanceRow) {
  return saveDetails(row, {
    predecessor_class: draft.predecessor === AUTO ? null : draft.predecessor,
    cover_crop_credit: draft.coverCrop === AUTO ? null : draft.coverCrop as Schemas['CoverCropCredit']
  })
}

const coverCropItems = computed(() => [
  { label: t('app.fertiliserReport.coverCrop.unstated'), value: AUTO },
  ...(['none', 'used_over_60', 'unused_over_60'] as const).map(value => ({ label: t(`app.fertiliserReport.coverCrop.${value}`), value }))
])

/** What the crop column asks for while the NAPV crop is open: wheat quality or barley use. */
function variantPrompt(row: BalanceRow): string {
  const keys = row.variant_options.map(option => option.key)
  if (keys.some(key => key.startsWith('weizen'))) return t('app.fertiliserReport.variantMissingWheat')
  if (keys.some(key => key.startsWith('ackerfutter'))) return t('app.fertiliserReport.variantMissingForage')
  return t('app.fertiliserReport.variantMissing')
}

function saveCarry(row: BalanceRow) {
  const value = parseDecimal(draft.carry)
  if (value !== null && Number.isNaN(value)) {
    toast.add({ title: t('app.fertiliserReport.detailErrors.invalid_number'), color: 'error', icon: 'i-lucide-circle-alert' })
    return Promise.resolve(false)
  }
  return saveDetails(row, { starting_carry: value })
}

function clearCarry(row: BalanceRow) {
  return saveDetails(row, { starting_carry: null })
}

// Where ÖPUL 16 does not apply, the carry-over is not a figure but a fact.
function carryApplies(row: BalanceRow): boolean {
  return !['not_participating', 'outside_area', 'previous_not_participating'].includes(row.carry_basis ?? '')
}

const notices = computed(() => rows.value.flatMap(row => row.notices.map(notice => ({ row, notice }))))
// One footnote per deviation, naming the Plots it concerns.
const deviations = computed(() => {
  const found = new Map<string, { deviation: Schemas['DeviationOut'], rows: BalanceRow[] }>()
  for (const row of rows.value) {
    for (const deviation of row.deviations) {
      const key = `${deviation.kind}|${deviation.citation.source_id}|${deviation.citation.ref}`
      const entry = found.get(key) ?? { deviation, rows: [] }
      entry.rows.push(row)
      found.set(key, entry)
    }
  }
  return [...found.values()]
})

function noticeText(notice: Schemas['NoticeOut']): string {
  return t(`app.fertiliserReport.notices.${notice.kind}`, {
    threshold: decimal(notice.threshold),
    carried: notice.carried === null ? '–' : decimal(notice.carried)
  })
}

function saveNote(row: BalanceRow) {
  return saveDetails(row, { fertilisation_note: draft.note })
}

async function saveAckerzahl(row: BalanceRow, value: number | null): Promise<boolean> {
  if (!farm.value) return false
  const { data } = await api.PATCH('/api/farms/{farm_id}/fields/{field_id}', {
    params: { path: { farm_id: farm.value.id, field_id: row.plot.field_id } },
    body: { ackerzahl: value }
  })
  if (!data) {
    toast.add({ title: t('app.inlineEdit.failed'), color: 'error', icon: 'i-lucide-circle-alert' })
    return false
  }
  await refresh()
  return true
}

const levelItems = computed(() => [
  { label: t('app.fertiliserReport.levelFromYield'), value: AUTO },
  ...(['low', 'medium', 'high1', 'high2', 'high3'] as const).map(level => ({ label: t(`app.fertiliserReport.levels.${level}`), value: level }))
])
const predecessorItems = computed(() => [
  { label: t('app.fertiliserReport.creditFromPredecessors'), value: AUTO },
  ...(report.value?.predecessor_classes ?? []).map(c => ({ label: `${c.label} · ${decimal(c.credit)} kg N/ha`, value: c.key }))
])
function variantItems(row: BalanceRow) {
  return [
    { label: t('app.fertiliserReport.variantAuto'), value: AUTO },
    ...row.variant_options.map(option => ({ label: option.label, value: option.key }))
  ]
}

// The settings the report applied, in one line for the header and the printout.
const settingsLine = computed(() => {
  const s = report.value?.settings
  if (!s) return ''
  const yesNo = (value: boolean | null | undefined, yes: string, no: string) =>
    value === null || value === undefined ? t('app.fertiliserReport.settingsUnstated', { what: yes }) : value ? yes : no
  return [
    yesNo(s.organic, t('app.fertiliserReport.settingsOrganic'), t('app.fertiliserReport.settingsConventional')),
    s.oepul_measures.length ? t('app.fertiliserReport.settingsOepul', { measures: s.oepul_measures.join(', ') }) : t('app.fertiliserReport.settingsNoOepul'),
    yesNo(s.irrigates, t('app.fertiliserReport.settingsIrrigates'), t('app.fertiliserReport.settingsNoIrrigation')),
    yesNo(s.keeps_animals, t('app.fertiliserReport.settingsAnimals'), t('app.fertiliserReport.settingsNoAnimals'))
  ].join(' · ')
})

async function openCell(row: BalanceRow, column: EditableColumn) {
  const group = groupOf(column)
  if (group && !openGroups.value[group.key]) toggleGroup(group.key)
  if (DETAIL_CELLS.includes(column)) startDraft(row)
  editingCell.value = `${row.plot.id}:${column}`
  await nextTick()
  document.querySelector(`[data-row="${row.plot.id}"]`)?.scrollIntoView({ block: 'center', behavior: 'smooth' })
}

async function fix(row: BalanceRow | null, item: MissingItem) {
  const action = fixAction(item)
  if (!action || !farm.value) return
  if (action.kind === 'settings') return navigateTo(localePath('/app/farm'))
  if (action.kind === 'cell') {
    if (!row) return
    if (!HARVEST_CELLS.includes(action.column) || onlyHarvest(row)) return openCell(row, action.column)
    if (item.task_id) return openTask(item.task_id)
    return recordHarvest(row)
  }
  if (action.kind === 'input' && item.farm_input_id) {
    const { data } = await api.GET('/api/farms/{farm_id}/farm-inputs/{input_id}', {
      params: { path: { farm_id: farm.value.id, input_id: item.farm_input_id } }
    })
    if (!data) return
    editingInput.value = data
    inputOpen.value = true
    return
  }
  if (action.kind === 'task' && item.task_id) return openTask(item.task_id)
}

const HARVEST_CELLS: EditableColumn[] = ['yield', 'moisture', 'protein']
const DETAIL_CELLS: EditableColumn[] = ['level', 'variant', 'cap', 'credit', 'carry']

function canFix(item: MissingItem): boolean {
  const action = fixAction(item)
  if (!action) return false
  if (action.kind === 'cell' && HARVEST_CELLS.includes(action.column)) return !locked.value
  if (action.kind === 'cell') return canEditDetails()
  return true
}

function fixLabel(item: MissingItem): string {
  const action = fixAction(item)
  if (action?.kind === 'cell') return t('app.fertiliserReport.fix.cell')
  if (action?.kind === 'settings') return t('app.fertiliserReport.fix.settings')
  return t(`app.fertiliserReport.fix.${action?.kind ?? 'task'}`)
}

function missingLabel(item: MissingItem): string {
  const text = t(`app.fertiliserReport.missing.${item.what}`)
  return item.farm_input_name ? `${text}: ${item.farm_input_name}` : text
}

function isFigure(column: Column): column is 'cap' | 'credit' | 'allowed' | 'applied' | 'removal' | 'balance' | 'balancePlot' {
  return ['cap', 'credit', 'allowed', 'applied', 'removal', 'balance', 'balancePlot'].includes(column)
}

function figure(row: BalanceRow, column: Column) {
  const figures = {
    cap: row.cap,
    credit: row.credit,
    allowed: row.allowed,
    applied: row.applied,
    removal: row.removal,
    balance: row.balance_per_ha,
    balancePlot: row.balance_per_plot
  } as const
  return figures[column as keyof typeof figures]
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
          {{ t('app.fertiliserReport.title') }}
        </h1>
        <p class="mt-1 max-w-3xl text-sm text-muted">
          {{ t('app.fertiliserReport.lead') }}
        </p>
      </div>
      <UButton
        v-if="report"
        icon="i-lucide-printer"
        :label="t('app.fertiliserReport.print')"
        data-testid="print-fertiliser-report"
        @click="print"
      />
    </div>

    <UAlert
      v-if="!farm"
      color="neutral"
      variant="subtle"
      icon="i-lucide-tractor"
      :description="t('app.fertiliserReport.noFarm')"
    />
    <UAlert
      v-else-if="year === null"
      color="neutral"
      variant="subtle"
      icon="i-lucide-wheat"
      :description="t('app.fertiliserReport.noYear')"
    />

    <template v-else-if="report && header">
      <div class="space-y-3 print:hidden">
        <UAlert
          color="neutral"
          variant="subtle"
          :icon="report.lock ? 'i-lucide-lock' : 'i-lucide-lock-open'"
          :description="t(report.lock ? 'app.fertiliserReport.locked' : 'app.fertiliserReport.open', { year: report.harvest_year })"
          data-testid="fertiliser-report-lock"
        />
        <UAlert
          v-if="missing.length || farmMissing.length"
          color="warning"
          variant="subtle"
          icon="i-lucide-circle-alert"
          :title="t('app.fertiliserReport.incompleteTitle')"
          :description="t('app.fertiliserReport.incompleteLead')"
          data-testid="fertiliser-report-incomplete"
        >
          <template #actions>
            <ul class="w-full divide-y divide-default text-sm">
              <li
                v-for="(item, index) in farmMissing"
                :key="`farm-${index}`"
                class="flex flex-wrap items-center justify-between gap-2 py-1.5"
                data-testid="fertiliser-report-missing"
              >
                <span>
                  {{ t('app.fertiliserReport.wholeFarmMissing') }}
                  · <span class="font-medium">{{ missingLabel(item) }}</span>
                </span>
                <UButton
                  v-if="canFix(item)"
                  size="xs"
                  color="neutral"
                  variant="outline"
                  icon="i-lucide-pencil"
                  :label="fixLabel(item)"
                  :data-testid="`fix-${item.what}`"
                  @click="fix(null, item)"
                />
              </li>
              <li
                v-for="({ row, item }, index) in missing"
                :key="index"
                class="flex flex-wrap items-center justify-between gap-2 py-1.5"
                data-testid="fertiliser-report-missing"
              >
                <span>
                  <span class="tabular-nums">{{ plotNumbers([row.plot]) }}</span>
                  · {{ landUseLabel(row.plot.land_use_name) }}
                  · <span class="font-medium">{{ missingLabel(item) }}</span>
                </span>
                <UButton
                  v-if="canFix(item)"
                  size="xs"
                  color="neutral"
                  variant="outline"
                  icon="i-lucide-pencil"
                  :label="fixLabel(item)"
                  :data-testid="`fix-${item.what}`"
                  @click="fix(row, item)"
                />
              </li>
            </ul>
          </template>
        </UAlert>
      </div>

      <AppPlotFilterPills
        v-if="allRows.length"
        v-model="filter"
        class="print:hidden"
        :plots="allRows.map(row => row.plot)"
      />

      <article
        class="rounded-lg border border-default bg-default p-4 sm:p-6 print:border-0 print:p-0"
        data-testid="fertiliser-report"
      >
        <header class="flex flex-wrap items-end justify-between gap-4 border-b border-default pb-4">
          <div>
            <h2 class="font-display text-2xl font-semibold text-highlighted">
              {{ t('app.fertiliserReport.title') }}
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
              <dd>{{ header.holder_name }}</dd>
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
              {{ report.harvest_year }}
            </dd>
          </dl>
        </header>

        <UAlert
          class="mt-4"
          color="neutral"
          variant="outline"
          icon="i-lucide-scale"
          :title="t('app.fertiliserReport.disclaimerTitle')"
          :description="t('app.fertiliserReport.disclaimer')"
          data-testid="fertiliser-report-disclaimer"
        />

        <h3 class="mt-6 text-lg font-semibold text-highlighted">
          {{ t('app.fertiliserReport.balanceTitle') }}
        </h3>
        <p class="text-xs text-muted">
          {{ t('app.fertiliserReport.unitsHint') }}
        </p>
        <p
          class="mt-1 text-xs text-muted"
          data-testid="fertiliser-report-settings"
        >
          {{ t('app.fertiliserReport.settingsTitle', { year: report.harvest_year }) }}: {{ settingsLine }}
          <ULink
            :to="localePath('/app/farm')"
            class="ml-1 underline decoration-dotted hover:text-primary print:hidden"
          >{{ t('app.fertiliserReport.settingsEdit') }}</ULink>
        </p>
        <p
          v-if="filtering"
          class="mt-1 text-xs font-medium text-warning"
          data-testid="fertiliser-report-filtered"
        >
          {{ t('app.fertiliserReport.filtered', { shown: rows.length, all: allRows.length }) }}
        </p>

        <div
          v-if="rows.length"
          class="overflow-x-auto print:overflow-visible"
          data-testid="balance-table"
        >
          <table class="mt-3 w-full text-left text-sm print:text-xs">
            <thead class="text-xs text-muted">
              <tr class="print:hidden">
                <th
                  colspan="3"
                  class="pt-1"
                />
                <th
                  v-for="group in GROUPS"
                  :key="group.key"
                  :colspan="shownColumns(group, openGroups[group.key]).length"
                  class="border-l border-default px-1 pt-1 text-center"
                >
                  <UButton
                    size="xs"
                    color="neutral"
                    variant="ghost"
                    :trailing-icon="openGroups[group.key] ? 'i-lucide-chevrons-right-left' : 'i-lucide-chevrons-left-right'"
                    :label="t(`app.fertiliserReport.groups.${group.key}`)"
                    :aria-expanded="openGroups[group.key]"
                    :title="t(openGroups[group.key] ? 'app.fertiliserReport.groupFold' : 'app.fertiliserReport.groupUnfold')"
                    :data-testid="`group-${group.key}`"
                    @click="toggleGroup(group.key)"
                  />
                </th>
                <th />
              </tr>
              <tr class="border-b border-default">
                <th class="py-2 pr-3 font-medium whitespace-nowrap">
                  {{ t('app.fertiliserReport.columns.plot') }}
                </th>
                <th class="py-2 pr-3 font-medium">
                  {{ t('app.fertiliserReport.columns.crop') }}
                </th>
                <th class="py-2 pr-3 text-right font-medium whitespace-nowrap">
                  {{ t('app.fertiliserReport.columns.area') }}
                </th>
                <th
                  v-for="column in columns"
                  :key="column"
                  class="py-2 pr-3 text-right font-medium whitespace-nowrap"
                  :class="divider(column)"
                  :data-testid="`column-${column}`"
                >
                  {{ t(`app.fertiliserReport.columns.${column}`) }}
                </th>
                <th class="py-2 print:hidden" />
              </tr>
            </thead>
            <tbody class="divide-y divide-default">
              <template
                v-for="row in rows"
                :key="row.plot.id"
              >
                <tr
                  class="align-top break-inside-avoid"
                  :class="{ 'text-muted': row.excluded }"
                  :data-row="row.plot.id"
                  data-testid="balance-row"
                >
                  <td class="py-1.5 pr-3 whitespace-nowrap">
                    <div class="flex items-center gap-1">
                      <span class="tabular-nums">{{ plotNumbers([row.plot]) }}</span>
                      <span
                        v-if="canEditDetails() || row.details.fertilisation_note"
                        class="print:hidden"
                        data-testid="cell-note"
                      >
                        <AppDetailPopover
                          :editable="canEditDetails()"
                          :label="t('app.fertiliserReport.note')"
                          :save="() => saveNote(row)"
                          @update:open="(open: boolean) => open && startDraft(row)"
                        >
                          <UIcon
                            :name="row.details.fertilisation_note ? 'i-lucide-sticky-note' : 'i-lucide-message-square-plus'"
                            class="size-3.5"
                            :class="row.details.fertilisation_note ? 'text-primary' : 'text-dimmed'"
                            :title="row.details.fertilisation_note ?? t('app.fertiliserReport.note')"
                          />
                          <template #form>
                            <UTextarea
                              v-model="draft.note"
                              :rows="3"
                              autoresize
                              class="w-full"
                              :placeholder="t('app.fertiliserReport.notePlaceholder')"
                              data-testid="detail-note"
                            />
                          </template>
                        </AppDetailPopover>
                      </span>
                    </div>
                    <span
                      v-if="row.plot.field_name"
                      class="block max-w-40 truncate text-xs text-muted"
                      :title="row.plot.field_name"
                      data-testid="balance-field-name"
                    >{{ row.plot.field_name }}</span>
                  </td>
                  <td class="py-1.5 pr-3">
                    {{ landUseLabel(row.plot.land_use_name) }}
                    <div
                      v-if="row.variant_options.length"
                      class="text-xs"
                      data-testid="cell-variant"
                    >
                      <AppDetailPopover
                        :open="cellIsOpen(row, 'variant')"
                        :editable="canEditDetails()"
                        :label="t('app.fertiliserReport.variant')"
                        :save="() => saveVariant(row)"
                        @update:open="(open: boolean) => setCell(row, 'variant', open)"
                      >
                        <span :class="row.crop ? 'text-muted' : 'text-warning'">
                          {{ row.crop ? row.crop.label : variantPrompt(row) }}
                        </span>
                        <template #form>
                          <USelect
                            v-model="draft.variant"
                            :items="variantItems(row)"
                            class="w-full"
                            data-testid="detail-variant"
                          />
                        </template>
                      </AppDetailPopover>
                    </div>
                    <span
                      v-else-if="row.crop && row.crop.label.toLowerCase() !== row.plot.land_use_name.toLowerCase()"
                      class="block text-xs text-muted"
                    >{{ row.crop.label }}</span>
                  </td>
                  <td class="py-1.5 pr-3 text-right tabular-nums">
                    {{ decimal(row.plot.declared_area_ha) }}
                  </td>
                  <template
                    v-for="column in columns"
                    :key="column"
                  >
                    <td
                      v-if="column === 'kg'"
                      :class="divider(column)"
                      class="py-1 pr-3 text-right"
                      data-testid="cell-kg"
                    >
                      <AppInlineNumber
                        :value="row.plot.kg_number"
                        :display="row.plot.kg_number === null ? '–' : String(row.plot.kg_number)"
                        :editable="canEditKg()"
                        :label="t('app.plots.kg.label')"
                        :min="1"
                        :max="99999"
                        integer
                        :save="value => saveKg(row, value)"
                        :editing="editingCell === `${row.plot.id}:kg`"
                        @update:editing="open => editingCell = open ? `${row.plot.id}:kg` : null"
                      />
                    </td>
                    <td
                      v-else-if="column === 'ackerzahl'"
                      :class="divider(column)"
                      class="py-1 pr-3 text-right"
                      data-testid="cell-ackerzahl"
                    >
                      <AppInlineNumber
                        v-if="!row.excluded"
                        :value="row.plot.ackerzahl"
                        :display="row.plot.ackerzahl === null ? '–' : String(row.plot.ackerzahl)"
                        :editable="canEditDetails()"
                        :label="t('app.fertiliserReport.columns.ackerzahl')"
                        :min="1"
                        :max="100"
                        integer
                        :save="value => saveAckerzahl(row, value)"
                        :editing="cellIsOpen(row, 'ackerzahl')"
                        @update:editing="open => setCell(row, 'ackerzahl', open)"
                      />
                    </td>
                    <td
                      v-else-if="row.excluded"
                      :class="divider(column)"
                      class="py-1.5 pr-3 text-xs italic"
                    >
                      <span
                        v-if="column === 'applied' && row.applied_parts.length"
                        class="font-medium not-italic tabular-nums text-warning"
                        :title="t('app.fertiliserReport.wholeFarm.excludedAppliedHint')"
                        data-testid="excluded-applied"
                      >{{ row.applied.value === null ? t('app.fertiliserReport.notAssessable') : kgN(row.applied.value, locale) }}</span>
                      <span v-else-if="column === columns.find(c => c !== 'kg' && c !== 'ackerzahl')">{{ t('app.fertiliserReport.excluded') }}</span>
                    </td>
                    <td
                      v-else-if="column === 'table'"
                      :class="divider(column)"
                      class="py-1.5 pr-3 text-right whitespace-nowrap"
                      :title="row.area_type ? t(`app.fertiliserReport.areaTypes.${row.area_type}`) : undefined"
                    >
                      {{ row.area_type ? t(`app.fertiliserReport.areaTypesShort.${row.area_type}`) : '–' }}
                    </td>
                    <td
                      v-else-if="column === 'yield' || column === 'moisture' || column === 'protein'"
                      :class="divider(column)"
                      class="py-1 pr-3 text-right whitespace-nowrap"
                      :data-testid="`cell-${column}`"
                    >
                      <AppInlineNumber
                        v-if="onlyHarvest(row)"
                        :value="harvestValue(row, column)"
                        :display="shown(harvestValue(row, column))"
                        :editable="!locked"
                        :label="t(`app.fertiliserReport.columns.${column}`)"
                        :min="0"
                        :max="column === 'yield' ? 500 : 100"
                        :save="value => saveHarvest(row, column, value)"
                        :editing="editingCell === `${row.plot.id}:${column}`"
                        @update:editing="open => editingCell = open ? `${row.plot.id}:${column}` : null"
                      />
                      <UButton
                        v-else-if="row.harvests.length > 1"
                        size="xs"
                        color="neutral"
                        variant="ghost"
                        :label="shown(harvestValue(row, column))"
                        :title="t('app.fertiliserReport.severalHarvests')"
                        class="tabular-nums"
                        @click="openTask(row.harvests[0]!.task_id)"
                      />
                      <UButton
                        v-else-if="column === 'yield' && !locked"
                        size="xs"
                        color="neutral"
                        variant="ghost"
                        icon="i-lucide-plus"
                        :label="t('app.fertiliserReport.recordHarvest')"
                        class="print:hidden"
                        data-testid="record-harvest"
                        @click="recordHarvest(row)"
                      />
                      <span v-else>–</span>
                    </td>
                    <td
                      v-else-if="column === 'level'"
                      :class="divider(column)"
                      class="py-1 pr-3 text-right whitespace-nowrap"
                      data-testid="cell-level"
                    >
                      <AppDetailPopover
                        :open="cellIsOpen(row, 'level')"
                        :editable="canEditDetails() && row.crop !== null"
                        :label="t('app.fertiliserReport.columns.level')"
                        :save="() => saveLevel(row)"
                        @update:open="(open: boolean) => setCell(row, 'level', open)"
                      >
                        {{ row.yield_level ? t(`app.fertiliserReport.levels.${row.yield_level}`) : '–' }}
                        <UIcon
                          v-if="row.yield_level_basis === 'chosen'"
                          name="i-lucide-hand"
                          class="size-3 text-primary"
                          :title="t('app.fertiliserReport.levelChosen', { reason: row.details.yield_level_reason ?? '' })"
                        />
                        <UIcon
                          v-else-if="row.yield_level_basis === 'ackerzahl'"
                          name="i-lucide-mountain"
                          class="size-3 text-muted"
                          :title="t('app.fertiliserReport.levelAckerzahl')"
                        />
                        <UIcon
                          v-if="row.yield_level_unverified"
                          name="i-lucide-triangle-alert"
                          class="size-3 text-warning"
                          :title="t('app.fertiliserReport.levelUnverified')"
                          data-testid="level-unverified"
                        />
                        <template #form>
                          <USelect
                            v-model="draft.level"
                            :items="levelItems"
                            class="w-full"
                            data-testid="detail-level"
                          />
                          <UFormField
                            v-if="draft.level !== AUTO"
                            :label="t('app.fertiliserReport.levelReason')"
                            :help="t('app.fertiliserReport.levelReasonHelp')"
                          >
                            <UInput
                              v-model="draft.reason"
                              class="w-full"
                              data-testid="detail-level-reason"
                            />
                          </UFormField>
                        </template>
                      </AppDetailPopover>
                    </td>
                    <td
                      v-else-if="column === 'cap' && (row.legume_condition_applies || row.crop?.basis === 'entered_cap' || row.cap.missing.includes('crop_not_listed'))"
                      :class="divider(column)"
                      class="py-1 pr-3 text-right whitespace-nowrap tabular-nums"
                      data-testid="cell-cap"
                    >
                      <AppDetailPopover
                        :open="cellIsOpen(row, 'cap')"
                        :editable="canEditDetails()"
                        :label="t('app.fertiliserReport.columns.cap')"
                        :save="() => saveCap(row)"
                        @update:open="(open: boolean) => setCell(row, 'cap', open)"
                      >
                        <AppFigureCell :figure="row.cap" />
                        <template #form>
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
                          <template v-else>
                            <UFormField :label="t('app.fertiliserReport.enteredCap')">
                              <UInput
                                v-model="draft.cap"
                                inputmode="decimal"
                                class="w-28"
                                data-testid="detail-cap"
                              />
                            </UFormField>
                            <UFormField
                              :label="t('app.fertiliserReport.enteredCapSource')"
                              :help="t('app.fertiliserReport.enteredCapHelp')"
                            >
                              <UInput
                                v-model="draft.source"
                                class="w-full"
                                data-testid="detail-cap-source"
                              />
                            </UFormField>
                          </template>
                        </template>
                      </AppDetailPopover>
                    </td>
                    <td
                      v-else-if="column === 'credit' && !row.excluded"
                      :class="divider(column)"
                      class="py-1 pr-3 text-right whitespace-nowrap tabular-nums"
                      data-testid="cell-credit"
                    >
                      <AppDetailPopover
                        :open="cellIsOpen(row, 'credit')"
                        :editable="canEditDetails()"
                        :label="t('app.fertiliserReport.columns.credit')"
                        :save="() => savePredecessor(row)"
                        @update:open="(open: boolean) => setCell(row, 'credit', open)"
                      >
                        <AppFigureCell :figure="row.credit" />
                        <UIcon
                          v-if="row.details.predecessor_class"
                          name="i-lucide-hand"
                          class="size-3 text-primary"
                          :title="t('app.fertiliserReport.creditChosen')"
                        />
                        <template #form>
                          <USelectMenu
                            v-model="draft.predecessor"
                            :items="predecessorItems"
                            value-key="value"
                            class="w-full"
                            data-testid="detail-predecessor"
                          />
                          <p class="text-xs text-muted">
                            {{ t('app.fertiliserReport.creditHelp') }}
                          </p>
                          <UFormField
                            :label="t('app.fertiliserReport.coverCrop.label')"
                            :help="t('app.fertiliserReport.coverCrop.help')"
                          >
                            <USelect
                              v-model="draft.coverCrop"
                              :items="coverCropItems"
                              class="w-full"
                              data-testid="detail-cover-crop"
                            />
                          </UFormField>
                        </template>
                      </AppDetailPopover>
                    </td>
                    <td
                      v-else-if="column === 'carry' && !row.excluded"
                      :class="divider(column)"
                      class="py-1 pr-3 text-right whitespace-nowrap tabular-nums"
                      data-testid="cell-carry"
                    >
                      <AppDetailPopover
                        :open="cellIsOpen(row, 'carry')"
                        :editable="canEditDetails() && row.carry_basis !== 'not_participating'"
                        :label="t('app.fertiliserReport.columns.carry')"
                        :save="() => saveCarry(row)"
                        :clear="row.details.starting_carry !== null && row.details.starting_carry !== undefined ? () => clearCarry(row) : undefined"
                        @update:open="(open: boolean) => setCell(row, 'carry', open)"
                      >
                        <AppFigureCell
                          v-if="carryApplies(row)"
                          :figure="row.carry"
                        />
                        <span
                          v-else
                          class="text-dimmed"
                          :title="t(`app.fertiliserReport.carryBasis.${row.carry_basis}`)"
                        >–</span>
                        <UIcon
                          v-if="row.carry_basis === 'starting'"
                          name="i-lucide-hand"
                          class="size-3 text-primary"
                          :title="t('app.fertiliserReport.carryBasis.starting')"
                        />
                        <template #form>
                          <UFormField
                            :label="t('app.fertiliserReport.startingCarry')"
                            :help="t('app.fertiliserReport.startingCarryHelp')"
                          >
                            <UInput
                              v-model="draft.carry"
                              inputmode="decimal"
                              class="w-28"
                              data-testid="detail-carry"
                            />
                          </UFormField>
                        </template>
                      </AppDetailPopover>
                    </td>
                    <td
                      v-else-if="isFigure(column)"
                      :class="divider(column)"
                      class="py-1.5 pr-3 text-right whitespace-nowrap tabular-nums"
                      :data-testid="`cell-${column}`"
                    >
                      <AppFigureCell
                        :figure="figure(row, column)"
                        :exceeded-by="column === 'applied' ? row.exceeded_by : undefined"
                      />
                      <UIcon
                        v-if="column === 'balance' && row.notices.length"
                        name="i-lucide-bell"
                        class="ml-1 size-3.5 text-warning"
                        :title="row.notices.map(noticeText).join(' · ')"
                        data-testid="balance-notice"
                      />
                    </td>
                  </template>
                  <td class="py-1 print:hidden">
                    <UButton
                      v-if="!row.excluded"
                      size="xs"
                      color="neutral"
                      variant="ghost"
                      :icon="expanded.has(row.plot.id) ? 'i-lucide-chevron-up' : 'i-lucide-chevron-down'"
                      :aria-label="expanded.has(row.plot.id) ? t('app.fertiliserReport.hide') : t('app.fertiliserReport.explain')"
                      :aria-expanded="expanded.has(row.plot.id)"
                      data-testid="explain-row"
                      @click="toggle(row)"
                    />
                  </td>
                </tr>
                <tr
                  v-if="expanded.has(row.plot.id)"
                  class="print:hidden"
                >
                  <td
                    :colspan="width"
                    class="bg-elevated/40 px-3 py-3"
                  >
                    <AppBalanceExplanation
                      :row="row"
                      :sources="report.sources"
                      @open-task="openTask"
                    />
                  </td>
                </tr>
              </template>
            </tbody>
          </table>
        </div>
        <p
          v-else
          class="mt-4 text-sm text-muted"
        >
          {{ filtering ? t('app.fertiliserReport.emptyFiltered') : t('app.fertiliserReport.empty', { year: report.harvest_year }) }}
        </p>

        <section
          v-if="notices.length"
          class="mt-6 text-sm"
          data-testid="fertiliser-report-notices"
        >
          <h3 class="font-semibold text-highlighted">
            {{ t('app.fertiliserReport.noticesTitle') }}
          </h3>
          <ul class="mt-1 space-y-0.5">
            <li
              v-for="({ row, notice }, index) in notices"
              :key="index"
            >
              <span class="tabular-nums">{{ plotNumbers([row.plot]) }}</span>
              {{ landUseLabel(row.plot.land_use_name) }}: {{ noticeText(notice) }}
            </li>
          </ul>
        </section>
        <section
          v-if="deviations.length"
          class="mt-6 text-sm"
          data-testid="fertiliser-report-deviations"
        >
          <h3 class="font-semibold text-highlighted">
            {{ t('app.fertiliserReport.deviationsTitle') }}
          </h3>
          <ul class="mt-1 space-y-0.5">
            <li
              v-for="({ deviation, rows: concerned }, index) in deviations"
              :key="index"
              data-testid="fertiliser-report-deviation"
            >
              <span class="font-medium tabular-nums">{{ plotNumbers(concerned.map(row => row.plot)) }}</span>:
              {{ t(`app.fertiliserReport.deviations.${deviation.kind}`) }}
              <span class="text-xs text-muted">({{ citationText(deviation.citation, report.sources) }})</span>
            </li>
          </ul>
        </section>

        <section
          v-if="excludedApplied.length"
          class="mt-6 text-sm"
          data-testid="fertiliser-report-excluded-applied"
        >
          <h3 class="font-semibold text-highlighted">
            {{ t('app.fertiliserReport.wholeFarm.excludedApplied') }}
          </h3>
          <ul class="mt-1 space-y-0.5">
            <li
              v-for="row in excludedApplied"
              :key="row.plot.id"
            >
              <span class="tabular-nums">{{ plotNumbers([row.plot]) }}</span>
              {{ landUseLabel(row.plot.land_use_name) }}:
              {{ row.applied.value === null ? t('app.fertiliserReport.notAssessable') : `${kgN(row.applied.value, locale)} kg N/ha` }}
              <span class="text-xs text-muted">({{ t('app.fertiliserReport.wholeFarm.excludedAppliedHint') }})</span>
            </li>
          </ul>
        </section>

        <AppWholeFarmReport
          :report="report.whole_farm"
          :sources="report.sources"
        />

        <section
          class="mt-6 border-t border-default pt-3 text-xs text-muted"
          data-testid="fertiliser-report-sources"
        >
          <h3 class="font-semibold text-default">
            {{ t('app.fertiliserReport.sourcesTitle') }}
          </h3>
          <ul class="mt-1 space-y-1">
            <li
              v-for="source in report.sources"
              :key="source.id"
            >
              <a
                :href="source.url"
                target="_blank"
                rel="noopener"
                class="underline decoration-dotted hover:text-primary"
              >{{ source.citation }}</a>
              · {{ t('app.fertiliserReport.retrieved', { date: day(source.retrieved_on) }) }}
              <span
                v-if="source.note"
                class="block"
              >{{ source.note }}</span>
            </li>
          </ul>
          <p class="mt-3">
            {{ t('app.fertiliserReport.footer', { date: producedOn }) }}
          </p>
          <p
            class="hidden print:block"
            data-testid="fertiliser-report-print-lock"
          >
            {{ t(locked ? 'app.fertiliserReport.wholeFarm.printLocked' : 'app.fertiliserReport.wholeFarm.printOpen', { year: report.harvest_year }) }}
          </p>
        </section>
      </article>
    </template>

    <div
      v-else-if="status === 'pending'"
      class="h-40 animate-pulse rounded-lg bg-elevated"
    />

    <AppFarmInputEditor
      v-if="farm"
      v-model:open="inputOpen"
      :farm-id="farm.id"
      :input="editingInput"
      :can-write="canWriteInputs"
      @changed="refresh()"
    />
    <AppTaskEditor
      v-if="farm"
      v-model:open="taskOpen"
      :farm-id="farm.id"
      :task="editingTask"
      :members="members ?? []"
      :harvest-year="year"
      :preset-plot-ids="newHarvestPlot ? [newHarvestPlot] : undefined"
      :preset-operation-type="newHarvestPlot ? 'harvest' : undefined"
      @changed="refresh()"
    />
  </div>
</template>
