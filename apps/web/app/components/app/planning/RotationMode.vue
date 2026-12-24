<script setup lang="ts">
import type { CommandPaletteGroup, CommandPaletteItem } from '@nuxt/ui'
import type { Schemas } from '@cropstar/api-client'
import type { CropPlanRow, LandUseOption, PlanCell, SeedOption } from '~/utils/crop-plan'
import { parsePlanCell, planCellText, seedLabel } from '~/utils/crop-plan'
import { batchOf, EditHistory } from '~/utils/planning-edits'
import type { Batch } from '~/utils/planning-edits'
import type { GridChange, GridColumn, GridGroup, GridPick } from '~/utils/planning-grid'
import type { PlanningRow } from '~/utils/planning'
import { chartPlots } from '~/utils/planning'
import { areaByCrop, areaByYear, hectaresByWeek } from '~/utils/planning-charts'
import { shownWeek } from '~/utils/operations-plan'
import { shortSource } from '~/utils/sources'
import CropPlanCell from '~/components/app/planning/CropPlanCell.vue'
import RotationCell from '~/components/app/planning/RotationCell.vue'

// Mode 1: the Crop Plan of the shown Plots for the next Harvest Years, the Standard Rotation
// each Plot follows, and the Suggestions that follow from it (ADR 0005: habit, never quality).
const props = defineProps<{
  farmId: string
  year: number
  rows: PlanningRow[]
  baseColumns: GridColumn<PlanningRow>[]
}>()

type Edit = Schemas['CropPlanEdit'] | Schemas['RotationEdit']
type Suggestion = Schemas['SuggestionOut']
type Note = Schemas['CropPlanOut']['notes'][number]
type Row = PlanningRow & CropPlanRow
interface PlanKey { plotId: string, year: number }

const ROTATION = 'rotation'

const { t, te, locale } = useI18n()
const api = useApi()
const toast = useToast()
const localePath = useLocalePath()

const { data: plan, refresh } = await useAsyncData(
  () => `planning-crop-plan-${props.farmId}-${props.year}`,
  async () => (await api.GET('/api/farms/{farm_id}/harvest-years/{year}/planning/crop-plan', {
    params: { path: { farm_id: props.farmId, year: props.year } }
  })).data ?? null,
  { watch: [() => props.year] }
)
const { data: landUseList } = await useAsyncData(
  () => `planning-land-uses-${props.farmId}`,
  async () => (await api.GET('/api/farms/{farm_id}/land-uses', { params: { path: { farm_id: props.farmId } } })).data ?? []
)

// Only for the week chart.
const { data: operationPlan } = await useAsyncData(
  () => `planning-rotation-operations-${props.farmId}-${props.year}`,
  async () => (await api.GET('/api/farms/{farm_id}/harvest-years/{year}/planning/operations', {
    params: { path: { farm_id: props.farmId, year: props.year } }
  })).data ?? null,
  { watch: [() => props.year] }
)

const landUses = computed<LandUseOption[]>(() => landUseList.value ?? [])
const landUseByCode = computed(() => new Map(landUses.value.map(l => [l.code, l])))
const seeds = computed<SeedOption[]>(() => plan.value?.seeds ?? [])
const seedById = computed(() => new Map<string, SeedOption>([
  ...seeds.value.map(s => [s.id, s] as const),
  // Archived seed stays readable where it was chosen.
  ...(plan.value?.entries ?? []).flatMap(e => e.seed ? [[e.seed.id, { ...e.seed, land_use_code: e.land_use_code }] as const] : [])
]))
const landUseName = (code: string) => {
  const found = landUseByCode.value.get(code)
  return found ? landUseLabel(found.name) : code
}

const planId = (key: PlanKey) => `${key.plotId}:${key.year}`
const cells = computed(() => new Map((plan.value?.entries ?? []).map(e => [
  planId({ plotId: e.plot_id, year: e.harvest_year }),
  { landUseCode: e.land_use_code, seedId: e.seed?.id ?? null } satisfies PlanCell
])))
const suggestions = computed(() => new Map((plan.value?.suggestions ?? []).map(s => [
  planId({ plotId: s.plot_id, year: s.harvest_year }), s
])))
const cellAt = (key: PlanKey): PlanCell | null => cells.value.get(planId(key)) ?? null
const suggestionAt = (key: PlanKey): Suggestion | null => suggestions.value.get(planId(key)) ?? null

const rotations = computed(() => plan.value?.rotations ?? [])
const defaultRotation = computed(() => rotations.value.find(r => r.is_default) ?? null)
const assigned = computed(() => new Map((plan.value?.assignments ?? []).map(a => [a.plot_id, a.standard_rotation_id])))
const rotationAt = (plotId: string): string | null => assigned.value.get(plotId) ?? null

const viewOnly = computed(() => !plan.value || plan.value.locked || !plan.value.can_edit)

const columnKey = (year: number) => `plan-${year}`
const yearOf = (column: string) => Number(column.slice('plan-'.length))

function origin(suggestion: Suggestion): string {
  const o = suggestion.origin
  return o.kind === 'standard_rotation'
    ? t('app.planning.rotation.fromRotation', { name: o.rotation_name, position: o.position })
    : t('app.planning.rotation.fromSuccessor', { after: landUseLabel(o.after_name), count: o.count }, o.count)
}

/** A note in one line, with where it comes from. */
function noteText(note: Note): string {
  const en = locale.value === 'en'
  const source = note.source.own ? t('app.rotations.editor.own') : shortSource(note.source)
  const text = note.kind === 'rotation_break'
    ? t('app.planning.rotation.breakNote', {
        name: (en && note.name_en) || note.name_de,
        years: note.min_years_between === note.max_years_between ? note.min_years_between : `${note.min_years_between}–${note.max_years_between}`,
        last: note.last_year
      })
    : (en && note.text_en) || note.text_de
  return `${text} (${source})`
}

const notesByCell = computed(() => {
  const byCell = new Map<string, string[]>()
  for (const note of plan.value?.notes ?? []) {
    const id = planId({ plotId: note.plot_id, year: note.harvest_year })
    byCell.set(id, [...byCell.get(id) ?? [], noteText(note)])
  }
  return byCell
})

/** The origin in a few words, for the picker. */
function shortOrigin(suggestion: Suggestion): string {
  const o = suggestion.origin
  return o.kind === 'standard_rotation'
    ? t('app.planning.rotation.fromRotationShort', { name: o.rotation_name, position: o.position })
    : t('app.planning.rotation.fromSuccessorShort', { after: landUseLabel(o.after_name), count: o.count })
}

const rows = computed<Row[]>(() => props.rows.map(row => ({
  ...row,
  suggested: Object.fromEntries((plan.value?.years ?? []).flatMap((year) => {
    const key = { plotId: row.id, year }
    const suggestion = cellAt(key) ? null : suggestionAt(key)
    return suggestion ? [[columnKey(year), origin(suggestion)]] : []
  })),
  notes: Object.fromEntries((plan.value?.years ?? []).flatMap((year) => {
    const lines = notesByCell.value.get(planId({ plotId: row.id, year }))
    return lines ? [[columnKey(year), lines.join('\n')]] : []
  })),
  defaultRotation: defaultRotation.value ? t('app.planning.rotation.defaultRotation', { name: defaultRotation.value.name }) : null
})))

function planText(key: PlanKey): string | null {
  const cell = cellAt(key)
  if (cell) return planCellText(cell, landUseByCode.value, seedById.value)
  const suggestion = suggestionAt(key)
  return suggestion ? landUseName(suggestion.land_use_code) : null
}

const columns = computed<GridColumn<Row>[]>(() => [
  ...props.baseColumns as GridColumn<Row>[],
  {
    key: ROTATION,
    title: t('app.planning.rotation.rotationColumn'),
    width: 170,
    picker: true,
    cell: RotationCell,
    value: row => rotations.value.find(r => r.id === rotationAt(row.id))?.name ?? null,
    cellKey: row => row.defaultRotation ?? ''
  },
  ...(plan.value?.years ?? []).map(year => ({
    key: columnKey(year),
    title: String(year),
    width: 160,
    group: 'plan',
    picker: true,
    cell: CropPlanCell,
    value: (row: Row) => planText({ plotId: row.id, year }),
    cellKey: (row: Row) => `${row.suggested[columnKey(year)] ?? ''}|${row.notes[columnKey(year)] ?? ''}`
  }))
])
const groups = computed<GridGroup[]>(() => plan.value?.years.length
  ? [{ key: 'plan', title: t('app.planning.rotation.group'), summary: columnKey(plan.value.years[0]!) }]
  : [])
const folded = ref<string[]>([])

// ── Applying, undoing and redoing ─────────────────────────────────────────

const history = new EditHistory<Edit>()
const grid = ref<{ focus: () => void, selectedCells: () => Promise<{ rowId: string, column: string }[]> } | null>(null)

async function send(edits: Edit[]): Promise<boolean> {
  const { data, error } = await api.POST('/api/farms/{farm_id}/harvest-years/{year}/planning/edits', {
    params: { path: { farm_id: props.farmId, year: props.year } },
    body: { edits }
  })
  if (data) {
    plan.value = data
    return true
  }
  const code = (error as { detail?: unknown } | undefined)?.detail
  const key = typeof code === 'string' ? `app.planning.errors.${code}` : ''
  toast.add({ title: key && te(key) ? t(key) : t('app.planning.errors.failed'), color: 'error', icon: 'i-lucide-circle-alert' })
  await refresh()
  return false
}

interface Changes {
  plan: { key: PlanKey, after: PlanCell | null }[]
  rotation: { plotId: string, after: string | null }[]
}

async function change({ plan: planChanges, rotation }: Changes) {
  const planBatch = batchOf(
    planChanges.map(c => ({ key: c.key, before: cellAt(c.key), after: c.after })),
    planId,
    (a, b) => a?.landUseCode === b?.landUseCode && a?.seedId === b?.seedId,
    (key, cell): Edit => ({ kind: 'crop_plan', plot_id: key.plotId, harvest_year: key.year, land_use_code: cell?.landUseCode ?? null, seed_id: cell?.seedId ?? null })
  )
  const rotationBatch = batchOf(
    rotation.map(c => ({ key: c.plotId, before: rotationAt(c.plotId), after: c.after })),
    plotId => plotId,
    (a, b) => a === b,
    (plotId, id): Edit => ({ kind: 'rotation', plot_id: plotId, standard_rotation_id: id })
  )
  const batch: Batch<Edit> = {
    edits: [...rotationBatch.edits, ...planBatch.edits],
    inverse: [...rotationBatch.inverse, ...planBatch.inverse]
  }
  if (batch.edits.length && await send(batch.edits)) history.record(batch)
}

function parseRotation(text: string | null): string | null | 'unknown' {
  if (text === null || !text.trim()) return null
  const wanted = text.trim().toLocaleLowerCase('de')
  return rotations.value.find(r => r.name.toLocaleLowerCase('de') === wanted)?.id ?? 'unknown'
}

function onChange(gridChanges: GridChange[]) {
  const result: Changes = { plan: [], rotation: [] }
  let unknown = 0
  for (const c of gridChanges) {
    if (c.column === ROTATION) {
      const after = parseRotation(c.value)
      if (after === 'unknown') unknown++
      else result.rotation.push({ plotId: c.rowId, after })
      continue
    }
    const after = parsePlanCell(c.value, landUses.value, seeds.value)
    if (after === 'unknown') unknown++
    else result.plan.push({ key: { plotId: c.rowId, year: yearOf(c.column) }, after })
  }
  if (unknown) {
    toast.add({ title: t('app.planning.rotation.unknown', { count: unknown }, unknown), color: 'warning', icon: 'i-lucide-circle-help' })
  }
  change(result)
}

async function undo() {
  const edits = history.undo()
  if (edits && !await send(edits)) history.redo()
}

async function redo() {
  const edits = history.redo()
  if (edits && !await send(edits)) history.undo()
}

// ── Confirming Suggestions ────────────────────────────────────────────────

const openSuggestions = computed(() => (plan.value?.suggestions ?? [])
  .filter(s => props.rows.some(row => row.id === s.plot_id) && !cellAt({ plotId: s.plot_id, year: s.harvest_year })))

function confirm(list: Suggestion[]) {
  return change({
    plan: list.map(s => ({ key: { plotId: s.plot_id, year: s.harvest_year }, after: { landUseCode: s.land_use_code, seedId: null } })),
    rotation: []
  })
}

async function confirmSelected() {
  const selected = await grid.value?.selectedCells() ?? []
  const keys = new Set(selected.filter(c => c.column.startsWith('plan-')).map(c => planId({ plotId: c.rowId, year: yearOf(c.column) })))
  await confirm(openSuggestions.value.filter(s => keys.has(planId({ plotId: s.plot_id, year: s.harvest_year }))))
}

// ── Picking ───────────────────────────────────────────────────────────────

const picking = ref<GridPick | null>(null)

function closePicker() {
  picking.value = null
  nextTick(() => grid.value?.focus())
}

function choose(after: Changes) {
  closePicker()
  change(after)
}

/** The Land Use before a plan year on that ground: the Plot's own, or the plan before it. */
function previousLandUse(plotId: string, year: number): string | null {
  if (year === props.year + 1) return props.rows.find(row => row.id === plotId)?.plot.land_use_code ?? null
  const key = { plotId, year: year - 1 }
  return cellAt(key)?.landUseCode ?? suggestionAt(key)?.land_use_code ?? null
}

function landUseItem(key: PlanKey, landUse: LandUseOption, suffix?: string): CommandPaletteItem {
  const current = cellAt(key)
  const label = landUseLabel(landUse.name)
  const set = (seedId: string | null) => choose({ plan: [{ key, after: { landUseCode: landUse.code, seedId } }], rotation: [] })
  const landUseSeeds = seeds.value.filter(seed => seed.land_use_code === landUse.code)
  const item: CommandPaletteItem = { label, suffix: suffix ?? landUse.code, active: current?.landUseCode === landUse.code }
  if (!landUseSeeds.length) return { ...item, onSelect: () => set(null) }
  return {
    ...item,
    placeholder: t('app.planning.rotation.pickSeed', { crop: label }),
    children: [
      { label: t('app.planning.rotation.noVariety'), icon: 'i-lucide-circle-dashed', onSelect: () => set(null) },
      ...landUseSeeds.map(seed => ({
        label: seedLabel(seed),
        suffix: seed.variety && seed.variety !== seed.name ? seed.name : undefined,
        icon: 'i-lucide-sprout',
        active: current?.seedId === seed.id,
        onSelect: () => set(seed.id)
      }))
    ]
  }
}

function planGroups(key: PlanKey): CommandPaletteGroup[] {
  const byLabel = (a: LandUseOption, b: LandUseOption) => landUseLabel(a.name).localeCompare(landUseLabel(b.name), 'de')
  const previous = previousLandUse(key.plotId, key.year)
  const frequent = (previous ? plan.value?.successors[previous] ?? [] : [])
    .filter(s => landUseByCode.value.has(s.code))
  const shown = new Set(frequent.map(s => s.code))
  const familiarCodes = new Set([...props.rows.map(row => row.plot.land_use_code), ...(plan.value?.entries ?? []).map(e => e.land_use_code)])
  const familiar = landUses.value.filter(l => familiarCodes.has(l.code) && !shown.has(l.code)).sort(byLabel)
  familiar.forEach(l => shown.add(l.code))
  const suggestion = cellAt(key) ? null : suggestionAt(key)
  const suggestedLandUse = suggestion ? landUseByCode.value.get(suggestion.land_use_code) ?? { code: suggestion.land_use_code, name: suggestion.land_use_name } : null
  return [
    ...(suggestion && suggestedLandUse
      ? [{ id: 'suggestion', label: t('app.planning.rotation.suggestion'), items: [landUseItem(key, suggestedLandUse, shortOrigin(suggestion))] }]
      : []),
    ...(cellAt(key) ? [{ id: 'clear', items: [{ label: t('app.planning.rotation.clear'), icon: 'i-lucide-eraser', onSelect: () => choose({ plan: [{ key, after: null }], rotation: [] }) }] }] : []),
    ...(frequent.length && previous
      ? [{ id: 'frequent', label: t('app.planning.rotation.frequentAfter', { crop: landUseName(previous) }), items: frequent.map(s => landUseItem(key, landUseByCode.value.get(s.code)!, t('app.planning.rotation.times', { count: s.count }))) }]
      : []),
    { id: 'familiar', label: t('app.planning.rotation.familiar'), items: familiar.map(l => landUseItem(key, l)) },
    { id: 'all', label: t('app.planning.rotation.all'), items: landUses.value.filter(l => !shown.has(l.code)).sort(byLabel).map(l => landUseItem(key, l)) }
  ]
}

function rotationGroups(plotId: string): CommandPaletteGroup[] {
  const current = rotationAt(plotId)
  return [{
    id: 'rotations',
    items: [
      {
        label: t('app.planning.rotation.followDefault'),
        suffix: defaultRotation.value?.name,
        icon: 'i-lucide-rotate-ccw',
        active: current === null,
        onSelect: () => choose({ plan: [], rotation: [{ plotId, after: null }] })
      },
      ...rotations.value.map(r => ({
        label: r.name,
        suffix: r.land_uses.map(l => landUseLabel(l.name)).join(' → '),
        active: current === r.id,
        onSelect: () => choose({ plan: [], rotation: [{ plotId, after: r.id }] })
      }))
    ]
  }]
}

// ── Charts ────────────────────────────────────────────────────────────────

const plots = computed(() => chartPlots(props.rows))
const worked = computed(() => (operationPlan.value?.operations ?? [])
  .map(o => ({ plot_id: o.plot_id, operation_type: o.operation_type, week: shownWeek(o) })))
const planYears = computed(() => [props.year, ...plan.value?.years ?? []])
const cropsOverYears = computed(() => areaByYear(plots.value, planYears.value, (plotId, year) => {
  if (year === props.year) {
    const plot = plots.value.find(p => p.id === plotId)
    return plot ? { crop: plot.crop, category: plot.category } : null
  }
  const entry = (plan.value?.entries ?? []).find(e => e.plot_id === plotId && e.harvest_year === year)
  return entry ? { crop: entry.land_use_name, category: landUseByCode.value.get(entry.land_use_code)?.category ?? 'other' } : null
}))

const pickerGroups = computed(() => {
  const pick = picking.value
  if (!pick) return []
  return pick.column === ROTATION ? rotationGroups(pick.rowId) : planGroups({ plotId: pick.rowId, year: yearOf(pick.column) })
})
</script>

<template>
  <div>
    <Teleport
      defer
      to="#planning-charts"
    >
      <AppPlanningCharts
        :year="year"
        :area="areaByCrop(plots)"
        :weeks="hectaresByWeek(worked, plots)"
        :third="{ kind: 'years', years: planYears, ...cropsOverYears }"
      />
    </Teleport>
    <Teleport
      defer
      to="#planning-actions"
    >
      <AppPlanningSuggestionBar
        v-if="!viewOnly && openSuggestions.length"
        testid="crop-plan-suggestions"
        :count="openSuggestions.length"
        @selected="confirmSelected"
        @all="confirm(openSuggestions)"
      />
      <AppPlanningHelpButton>
        <p>{{ t('app.planning.modes.rotation.lead') }}</p>
        <p
          v-if="!rotations.length && !viewOnly"
          data-testid="no-rotations"
        >
          {{ t('app.planning.rotation.noRotations') }}
          <ULink
            :to="localePath('/app/farm')"
            class="underline decoration-dotted hover:text-primary"
          >{{ t('app.planning.rotation.toRotations') }}</ULink>
        </p>
      </AppPlanningHelpButton>
    </Teleport>
    <AppPlanningGrid
      ref="grid"
      v-model:folded="folded"
      :row-height="34"
      :rows="rows"
      :columns="columns"
      :groups="groups"
      :readonly="viewOnly"
      @change="onChange"
      @pick="pick => picking = viewOnly ? null : pick"
      @undo="undo"
      @redo="redo"
    />
    <AppPlanningGridPicker
      v-if="picking"
      :pick="picking"
      :groups="pickerGroups"
      :placeholder="picking.column === ROTATION ? t('app.planning.rotation.pickRotation') : t('app.planning.rotation.pickCrop')"
      @close="closePicker"
    />
    <Teleport
      defer
      to="#planning-sources"
    >
      <AppSourceList :sources="(plan?.notes ?? []).map(n => n.source)" />
    </Teleport>
  </div>
</template>
