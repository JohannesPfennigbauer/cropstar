<script setup lang="ts" generic="Row extends { id: string }">
import { VGrid, VGridVueTemplate } from '@revolist/vue3-datagrid'
import type { BeforeRangeSaveDataDetails, BeforeSaveDataDetails, ColumnDataSchemaModel, ColumnGrouping, ColumnRegular, RevoGridCustomEvent } from '@revolist/vue3-datagrid'
import type { GridChange, GridColumn, GridGroup, GridPick } from '~/utils/planning-grid'
import { pasteCells, visibleColumns } from '~/utils/planning-grid'
import PlanningGridCell from './PlanningGridCell.vue'

// The one place that knows the grid library. The page passes rows and columns; every change
// comes back as `change` and the grid never keeps data of its own: the page decides and
// passes new rows.
const props = withDefaults(defineProps<{
  rows: Row[]
  columns: GridColumn<Row>[]
  groups?: GridGroup[]
  rowHeight?: number
  readonly?: boolean
}>(), { groups: () => [], rowHeight: 30, readonly: false })

const emit = defineEmits<{
  change: [changes: GridChange[]]
  pick: [pick: GridPick]
  undo: []
  redo: []
}>()

const { t } = useI18n()

const folded = defineModel<string[]>('folded', { default: () => [] })

function toggle(group: string) {
  folded.value = folded.value.includes(group) ? folded.value.filter(g => g !== group) : [...folded.value, group]
}

const ROW = '__row'

const source = computed(() => props.rows.map((row) => {
  const model: Record<string, unknown> = { [ROW]: row }
  for (const column of props.columns) model[column.key] = column.value(row)
  return model
}))

function regular(column: GridColumn<Row>): ColumnRegular {
  const group = props.groups.find(g => g.key === column.group && g.summary === column.key)
  return {
    prop: column.key,
    name: column.title,
    size: column.width,
    pin: column.pinned ? 'colPinStart' : undefined,
    readonly: props.readonly || ((schema) => {
      const row = schema.model?.[ROW] as Row | undefined
      if (!row) return true
      return typeof column.readonly === 'function' ? column.readonly(row) : Boolean(column.readonly)
    }),
    cellProperties: (schema) => {
      const row = schema.model?.[ROW] as Row | undefined
      const locked = !props.readonly && row !== undefined && typeof column.readonly === 'function' && column.readonly(row)
      return { class: { 'cs-right': column.align === 'right', 'cs-locked': locked } }
    },
    // The library reuses a cell's Vue instance and does not reliably re-render it; a key
    // from row and value gives every changed cell a fresh one.
    cellTemplate: column.cell
      ? VGridVueTemplate<ColumnDataSchemaModel>(PlanningGridCell, { cell: column.cell }, {
          key: ({ model, prop }) => {
            const row = model[ROW] as Row | undefined
            return [String(prop), row?.id, String(model[prop]), row && column.cellKey ? column.cellKey(row) : ''].join('|')
          }
        })
      : undefined,
    // A group folds and unfolds from the header of the column it keeps.
    columnTemplate: group
      ? (h, { name }) => h('span', { class: 'cs-head' }, [
          h('span', {}, name),
          h('button', {
            'type': 'button',
            'class': 'cs-fold',
            'title': t(folded.value.includes(group.key) ? 'app.planning.grid.unfold' : 'app.planning.grid.fold'),
            'aria-expanded': String(!folded.value.includes(group.key)),
            'data-testid': `fold-${group.key}`,
            'onClick': (event: MouseEvent) => {
              event.stopPropagation()
              toggle(group.key)
            }
          }, folded.value.includes(group.key) ? '⟷' : '⟵⟶')
        ])
      : undefined
  }
}

const gridColumns = computed<(ColumnRegular | ColumnGrouping)[]>(() => {
  const shown = visibleColumns(props.columns, props.groups, new Set(folded.value))
  const result: (ColumnRegular | ColumnGrouping)[] = []
  for (const column of shown) {
    const group = props.groups.find(g => g.key === column.group)
    if (!group) {
      result.push(regular(column))
      continue
    }
    const last = result.at(-1)
    if (last && 'children' in last && last.name === group.title) last.children.push(regular(column))
    else result.push({ name: group.title, children: [regular(column)] })
  }
  return result
})

function text(value: unknown): string | null {
  if (value === null || value === undefined || value === '') return null
  return String(value)
}

// Cells render outside the app's component tree, so they cannot use context-bound components
// such as tooltips. A cell marks its hint with `data-tip`; the grid shows one shared tooltip.
const tip = ref<{ text: string, x: number, y: number } | null>(null)

function onPointerOver(event: PointerEvent) {
  const target = (event.target as HTMLElement | null)?.closest<HTMLElement>('[data-tip]')
  if (!target?.dataset.tip) {
    tip.value = null
    return
  }
  const rect = target.getBoundingClientRect()
  tip.value = { text: target.dataset.tip, x: rect.left + rect.width / 2, y: rect.bottom + 6 }
}

function rowIdOf(model: Record<string, unknown> | undefined): string | null {
  return (model?.[ROW] as Row | undefined)?.id ?? null
}

// The keys typed in quick succession, which may open a picker.
let typed: { keys: string, at: number } | null = null
// A picker that has not taken the focus yet; keys typed until then are its search.
let opening: GridPick | null = null

// Columns with a picker never open the text editor; the page shows its own instead.
function onBeforeEditStart(event: RevoGridCustomEvent<BeforeSaveDataDetails>) {
  const column = props.columns.find(c => c.key === String(event.detail.prop))
  if (!column?.picker) return
  event.preventDefault()
  if (opening) return
  tip.value = null
  const { model, rowIndex, colIndex, colType } = event.detail
  const rowId = rowIdOf(model as Record<string, unknown>)
  const cell = gridRef.value?.$el.querySelector(`revogr-data[col-type="${colType}"] .rgCell[data-rgrow="${rowIndex}"][data-rgcol="${colIndex}"]`)
  if (!rowId || !cell) return
  const { left, top, bottom, width } = cell.getBoundingClientRect()
  // The grid does not pass on the keys that opened the editor, which may take it a moment.
  const search = typed && Date.now() - typed.at < 300 ? typed.keys : ''
  typed = null
  opening = reactive({ rowId, column: column.key, rect: { left, top, bottom, width }, search })
  emit('pick', opening)
}

function onKeydown(event: KeyboardEvent) {
  if (event.key.length !== 1 || event.ctrlKey || event.metaKey || event.altKey) return
  if (opening) {
    opening.search += event.key
    event.preventDefault()
    event.stopPropagation()
    return
  }
  const now = Date.now()
  typed = { keys: typed && now - typed.at < 300 ? typed.keys + event.key : event.key, at: now }
}

// Once something else has the focus, typing belongs to it again.
function onFocusIn(event: FocusEvent) {
  if (!(event.target as HTMLElement).closest('.planning-grid')) opening = null
}
onMounted(() => document.addEventListener('focusin', onFocusIn))
onBeforeUnmount(() => document.removeEventListener('focusin', onFocusIn))

// Undo and redo are the page's: it knows what the edits meant. They work from anywhere on the
// page, e.g. right after a toolbar button, but not while typing in a field.
function onUndoKeys(event: KeyboardEvent) {
  const target = event.target as HTMLElement | null
  if (!(event.ctrlKey || event.metaKey) || target?.closest('input, textarea, [contenteditable="true"], [role="dialog"]')) return
  const key = event.key.toLowerCase()
  if (key === 'z' && !event.shiftKey) emit('undo')
  else if (key === 'y' || (key === 'z' && event.shiftKey)) emit('redo')
  else return
  event.preventDefault()
}
onMounted(() => document.addEventListener('keydown', onUndoKeys))
onBeforeUnmount(() => document.removeEventListener('keydown', onUndoKeys))

/** Gives the keyboard back to the grid, e.g. after the page's picker closed. */
function focus() {
  gridRef.value?.$el.querySelector<HTMLElement>('revogr-data[col-type="rgCol"]')?.focus()
}

/** The cells of the selected range, or the focused cell; for page actions on a selection. */
async function selectedCells(): Promise<{ rowId: string, column: string }[]> {
  const grid = gridRef.value?.$el
  const range = grid ? await grid.getSelectedRange() ?? await focusedRange(grid) : null
  if (!range) return []
  const keys = shownKeys.value[range.colType === 'colPinStart' ? 'pinned' : 'main']
  const cells: { rowId: string, column: string }[] = []
  for (let y = range.y; y <= range.y1; y++) {
    for (let x = range.x; x <= range.x1; x++) {
      const row = props.rows[y]
      const column = keys[x]
      if (row && column) cells.push({ rowId: row.id, column })
    }
  }
  return cells
}

defineExpose({ focus, selectedCells })

// Typing or deleting in one cell.
function onBeforeEdit(event: RevoGridCustomEvent<BeforeSaveDataDetails>) {
  event.preventDefault()
  const { model, prop, val } = event.detail
  const rowId = rowIdOf(model as Record<string, unknown>)
  if (rowId) emit('change', [{ rowId, column: String(prop), value: text(val) }])
}

const gridRef = ref<{ $el: HTMLRevoGridElement } | null>(null)

function editable(column: GridColumn<Row> | undefined, row: Row): column is GridColumn<Row> {
  if (!column || props.readonly) return false
  return !(typeof column.readonly === 'function' ? column.readonly(row) : Boolean(column.readonly))
}

// Pasting as in a spreadsheet: a copied block fills a larger selected range by repetition;
// otherwise it lands at the selection's start. The grid's own paste only does the latter.
async function onBeforePasteApply(event: CustomEvent<{ parsed: string[][] }>) {
  event.preventDefault()
  const grid = gridRef.value?.$el
  if (!grid) return
  const range = await grid.getSelectedRange() ?? await focusedRange(grid)
  if (!range) return
  const keys = shownKeys.value[range.colType === 'colPinStart' ? 'pinned' : 'main']
  const changes: GridChange[] = []
  for (const cell of pasteCells(event.detail.parsed, range)) {
    const row = props.rows[cell.row]
    const column = props.columns.find(c => c.key === keys[cell.column])
    if (row && editable(column, row)) changes.push({ rowId: row.id, column: column.key, value: text(cell.value) })
  }
  if (changes.length) emit('change', changes)
}

async function focusedRange(grid: HTMLRevoGridElement) {
  const focused = await grid.getFocused()
  if (!focused) return null
  const { x, y } = focused.cell
  return { x, y, x1: x, y1: y, colType: focused.colType }
}

const shownKeys = computed(() => {
  const shown = visibleColumns(props.columns, props.groups, new Set(folded.value))
  return {
    pinned: shown.filter(c => c.pinned).map(c => c.key),
    main: shown.filter(c => !c.pinned).map(c => c.key)
  }
})

// Filling or deleting over a range.
function onBeforeRangeEdit(event: RevoGridCustomEvent<BeforeRangeSaveDataDetails>) {
  event.preventDefault()
  const { data, models } = event.detail
  const changes: GridChange[] = []
  for (const [index, values] of Object.entries(data)) {
    const rowId = rowIdOf(models[Number(index)] as Record<string, unknown> | undefined)
    if (!rowId) continue
    for (const [column, value] of Object.entries(values as Record<string, unknown>)) {
      const definition = props.columns.find(c => c.key === column)
      const row = (models[Number(index)] as Record<string, unknown>)[ROW] as Row
      const readonly = props.readonly || (typeof definition?.readonly === 'function' ? definition.readonly(row) : Boolean(definition?.readonly))
      if (!definition || readonly) continue
      changes.push({ rowId, column, value: text(value) })
    }
  }
  if (changes.length) emit('change', changes)
}
</script>

<template>
  <div
    class="planning-grid"
    data-testid="planning-grid"
    @pointerover="onPointerOver"
    @pointerleave="tip = null"
    @keydown.capture="onKeydown"
  >
    <VGrid
      ref="gridRef"
      :source="source"
      :columns="gridColumns"
      :row-size="rowHeight"
      :range="true"
      :use-clipboard="true"
      :resize="false"
      :can-move-columns="false"
      theme="compact"
      @beforeeditstart="onBeforeEditStart"
      @beforeedit="onBeforeEdit"
      @beforerangeedit="onBeforeRangeEdit"
      @beforepasteapply="onBeforePasteApply"
    />
    <Teleport to="body">
      <div
        v-if="tip"
        role="tooltip"
        class="pointer-events-none fixed z-50 max-w-sm -translate-x-1/2 rounded-md bg-inverted px-2 py-1 text-xs whitespace-pre-line text-inverted shadow-sm"
        :style="{ left: `${tip.x}px`, top: `${tip.y}px` }"
        data-testid="planning-grid-tip"
      >
        {{ tip.text }}
      </div>
    </Teleport>
  </div>
</template>

<style scoped>
/* One screen high below the sticky top bar, so scrolled down it fills the window. */
.planning-grid {
  height: calc(100vh - 4.5rem);
  min-height: 24rem;
}

.planning-grid :deep(revo-grid) {
  height: 100%;
  font-family: inherit;
  font-size: 0.75rem;
  --revo-grid-header-height: 28px;
  --revo-grid-primary: var(--ui-primary);
  --revo-grid-primary-transparent: color-mix(in oklab, var(--ui-primary) 80%, transparent);
  --revo-grid-selection-border: var(--ui-primary);
  --revo-grid-selection-bg: color-mix(in oklab, var(--ui-primary) 8%, transparent);
  --revo-grid-autofill-handle-bg: var(--ui-primary);
  --revo-grid-autofill-handle-border: var(--ui-bg);
  --revo-grid-header-bg: var(--ui-bg-elevated);
  --revo-grid-header-color: var(--ui-text-muted);
  --revo-grid-cell-border: var(--ui-border);
  --revo-grid-header-border: var(--ui-border);
  --revo-grid-focused-bg: color-mix(in oklab, var(--ui-primary) 12%, transparent);
  --revo-grid-row-hover: color-mix(in oklab, var(--ui-bg-elevated) 60%, transparent);
}

.planning-grid :deep(.rgHeaderCell) {
  font-weight: 500;
  font-size: 0.6875rem;
}

/* Dense like a spreadsheet: little room around, second lines small. */
.planning-grid :deep(.rgCell),
.planning-grid :deep(.rgHeaderCell) {
  padding-inline: 0.375rem;
}

.planning-grid :deep(.text-xs) {
  font-size: 0.6875rem;
  line-height: 0.8125rem;
}

/* The library wraps each custom cell in an inline span, whose line boxes would lie over the
   cell's own content and swallow clicks and hovers. */
.planning-grid :deep(.rgCell > span) {
  display: block;
  height: 100%;
}

/* Typing keeps the page's warm background, only a little lighter. */
.planning-grid :deep(revogr-edit),
.planning-grid :deep(revogr-edit input) {
  background-color: color-mix(in oklab, var(--ui-bg) 55%, white);
  color: var(--ui-text);
  font: inherit;
  outline: none;
}

/* Read-only is the normal state of the base columns; it must not look disabled. */
.planning-grid :deep(.rgCell.disabled) {
  background-color: transparent;
}

.planning-grid :deep(revogr-data[col-type="colPinStart"] .rgCell) {
  background-color: var(--ui-bg);
}

.planning-grid :deep(.rgCell.cs-locked) {
  color: var(--ui-text-muted);
  background-image: repeating-linear-gradient(135deg, transparent 0 6px, color-mix(in oklab, var(--ui-border) 50%, transparent) 6px 7px);
}

.planning-grid :deep(.rgCell.cs-right) {
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.planning-grid :deep(.cs-head) {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.25rem;
  width: 100%;
}

.planning-grid :deep(.cs-fold) {
  cursor: pointer;
  color: var(--ui-text-dimmed);
  font-size: 0.7rem;
}

.planning-grid :deep(.cs-fold:hover) {
  color: var(--ui-primary);
}
</style>
