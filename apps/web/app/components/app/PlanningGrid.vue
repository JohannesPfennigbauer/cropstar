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
  const opening = folded.value.includes(group)
  folded.value = opening ? folded.value.filter(g => g !== group) : [...folded.value, group]
  // The hover hint of the clicked handle no longer fits.
  tip.value = null
  if (opening) nextTick(() => setTimeout(() => reveal(group), 50))
}

/** Scrolls what just opened into view: as far as needed, but never past its handle. */
function reveal(group: string) {
  const viewport = gridRef.value?.$el.querySelector<HTMLElement>('revogr-viewport-scroll.rgCol')
  if (!viewport) return
  const main = visibleColumns(props.columns, props.groups, new Set(folded.value)).filter(c => !c.pinned)
  const first = main.findIndex(c => c.group === group)
  if (first < 0) return
  const width = (columns: GridColumn<Row>[]) => columns.reduce((sum, c) => sum + c.width, 0)
  const start = width(main.slice(0, first))
  const end = start + width(main.filter(c => c.group === group))
  const x = Math.min(start, Math.max(viewport.scrollLeft, end - viewport.clientWidth))
  if (x !== viewport.scrollLeft) gridRef.value?.$el.scrollToCoordinate({ x })
}

const ROW = '__row'

const source = computed(() => props.rows.map((row) => {
  const model: Record<string, unknown> = { [ROW]: row }
  for (const column of props.columns) model[column.key] = column.value(row)
  return model
}))

function regular(column: GridColumn<Row>, start: boolean): ColumnRegular {
  // A group's handle: an arrow and the group's name written upwards, to fold and open it.
  const group = props.groups.find(g => g.key === column.group && g.handle === column.key)
  const stub = group !== undefined
  const open = group ? !folded.value.includes(group.key) : false
  const foldTitle = t(open ? 'app.planning.grid.fold' : 'app.planning.grid.unfold')
  const marks = { 'cs-narrow': stub, 'cs-group-start': start }
  return {
    prop: column.key,
    name: column.title,
    size: column.width,
    minSize: stub ? column.width : undefined,
    columnProperties: stub || start ? () => ({ class: marks }) : undefined,
    pin: column.pinned ? (column.pinned === 'end' ? 'colPinEnd' : 'colPinStart') : undefined,
    readonly: props.readonly || ((schema) => {
      const row = schema.model?.[ROW] as Row | undefined
      if (!row) return true
      return typeof column.readonly === 'function' ? column.readonly(row) : Boolean(column.readonly)
    }),
    cellProperties: (schema) => {
      const row = schema.model?.[ROW] as Row | undefined
      const hatched = column.hatched ?? (typeof column.readonly === 'function' ? column.readonly : undefined)
      return { class: { 'cs-right': column.align === 'right', ...marks, 'cs-locked': !props.readonly && row !== undefined && Boolean(hatched?.(row)) } }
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
    columnTemplate: stub || column.hint
      ? (h, { name }) => {
          if (group) {
            return h('button', {
              'type': 'button',
              'class': 'cs-stub',
              'aria-label': `${group.title} · ${foldTitle}`,
              'aria-expanded': String(open),
              'data-tip': `${group.title} · ${foldTitle}`,
              'data-testid': `fold-${group.key}`,
              'onClick': (event: MouseEvent) => {
                event.stopPropagation()
                toggle(group.key)
              }
            }, [h('span', { 'aria-hidden': 'true' }, open ? '◂' : '▸'), h('span', { class: 'cs-vertical' }, group.title)])
          }
          return h('span', { 'class': 'cs-head', 'data-tip': column.hint }, [
            h('span', {}, [name, h('span', { 'class': 'cs-hint', 'aria-hidden': 'true' }, '?')])
          ])
        }
      : undefined
  }
}

const gridColumns = computed<(ColumnRegular | ColumnGrouping)[]>(() => {
  const shown = visibleColumns(props.columns, props.groups, new Set(folded.value))
  const result: (ColumnRegular | ColumnGrouping)[] = []
  let lastKey: string | undefined
  for (const [index, column] of shown.entries()) {
    const group = props.groups.find(g => g.key === column.group)
    // A heavier line sets each group, and the column pinned at the end, apart.
    const start = index > 0 && (column.group !== shown[index - 1]!.group || (column.pinned === 'end' && shown[index - 1]!.pinned !== 'end'))
    if (!group) {
      result.push(regular(column, start))
      lastKey = undefined
      continue
    }
    const last = result.at(-1)
    if (group.handle === column.key) {
      // The handle stands alone, too narrow for a title above it.
      const own = { name: '', children: [regular(column, start)] }
      result.push(start ? { ...own, columnProperties: () => ({ class: 'cs-group-start' }) } : own)
      lastKey = undefined
    }
    else if (last && 'children' in last && lastKey === group.key) {
      last.children.push(regular(column, start))
    }
    else {
      const grouping = { name: group.title, children: [regular(column, start)] }
      result.push(start ? { ...grouping, columnProperties: () => ({ class: 'cs-group-start' }) } : grouping)
      lastKey = group.key
    }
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
  // What goes into a cell's text field, or what a confirmed entry ends, opens no picker.
  if ((event.target as HTMLElement).closest('input, textarea') || event.key === 'Enter' || event.key === 'Tab') {
    typed = null
    return
  }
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

/** Scrolls to a cell and focuses it, e.g. one another page points to. */
async function focusCell(rowId: string, column: string) {
  const grid = gridRef.value?.$el
  const y = props.rows.findIndex(row => row.id === rowId)
  const x = shownKeys.value.rgCol.indexOf(column)
  if (!grid || y < 0 || x < 0) return
  grid.scrollIntoView({ block: 'nearest' })
  await grid.scrollToColumnProp(column)
  await grid.scrollToRow(y)
  await grid.setCellsFocus({ x, y }, { x, y }, 'rgCol', 'rgRow')
}

/** The cells of the selected range, or the focused cell; for page actions on a selection. */
async function selectedCells(): Promise<{ rowId: string, column: string }[]> {
  const grid = gridRef.value?.$el
  const range = grid ? await grid.getSelectedRange() ?? await focusedRange(grid) : null
  if (!range) return []
  const keys = keysOf(range.colType)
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

defineExpose({ focus, focusCell, selectedCells })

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
  const keys = keysOf(range.colType)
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

/** The column keys of each section of the grid, in the order shown. */
const shownKeys = computed(() => {
  const shown = visibleColumns(props.columns, props.groups, new Set(folded.value))
  return {
    colPinStart: shown.filter(c => c.pinned === true).map(c => c.key),
    rgCol: shown.filter(c => !c.pinned).map(c => c.key),
    colPinEnd: shown.filter(c => c.pinned === 'end').map(c => c.key)
  }
})

function keysOf(colType: string): string[] {
  return shownKeys.value[colType as keyof typeof shownKeys.value] ?? shownKeys.value.rgCol
}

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
    @pointerdown.capture="typed = null"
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

/* On the row, not the cell: the row draws the line below it, which a cell would cover. */
.planning-grid :deep(revogr-data[col-type="colPinStart"] .rgRow),
.planning-grid :deep(revogr-data[col-type="colPinEnd"] .rgRow) {
  background-color: var(--ui-bg);
}

/* A folded group's stand-in: a narrow tinted column, its name written upwards over the header. */
.planning-grid :deep(.rgCell.cs-narrow),
.planning-grid :deep(.rgHeaderCell.cs-narrow) {
  padding-inline: 0;
  text-align: center;
}

.planning-grid :deep(.rgCell.cs-narrow) {
  background-color: color-mix(in oklab, var(--ui-primary) 7%, var(--ui-bg));
}

.planning-grid :deep(.rgHeaderCell.cs-narrow),
.planning-grid :deep(.rgHeaderCell.cs-narrow .header-content) {
  overflow: visible;
}

.planning-grid :deep(.cs-stub) {
  position: absolute;
  bottom: 2px;
  left: 1px;
  right: 1px;
  z-index: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 1px;
  height: calc(2 * var(--revo-grid-header-height) - 4px);
  border-radius: 0.25rem;
  background: color-mix(in oklab, var(--ui-primary) 18%, var(--ui-bg));
  color: var(--ui-primary);
  font-weight: 700;
  line-height: 1;
  cursor: pointer;
}

.planning-grid :deep(.cs-stub:hover) {
  background: color-mix(in oklab, var(--ui-primary) 32%, var(--ui-bg));
}

.planning-grid :deep(.cs-vertical) {
  font-size: 0.625rem;
  writing-mode: vertical-rl;
  transform: rotate(180deg);
}

.planning-grid :deep(.rgCell.cs-group-start),
.planning-grid :deep(.rgHeaderCell.cs-group-start) {
  box-shadow: inset 2px 0 0 0 var(--ui-border-accented);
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

.planning-grid :deep(.cs-hint) {
  margin-left: 0.2rem;
  font-size: 0.625rem;
  color: var(--ui-text-dimmed);
  vertical-align: super;
}

/* What is planned and what is done are told apart by frame and fill (see OperationCell). */
.planning-grid :deep(.cs-suggested),
.planning-grid :deep(.cs-planned),
.planning-grid :deep(.cs-done) {
  border: 1px solid transparent;
  border-radius: 0.25rem;
}

.planning-grid :deep(.cs-suggested) {
  border-style: dashed;
  border-color: var(--ui-border-accented);
  color: var(--ui-text-muted);
  font-style: italic;
}

.planning-grid :deep(.cs-planned) {
  border-color: var(--ui-border-accented);
  background-color: color-mix(in oklab, var(--ui-bg) 40%, white);
}

.planning-grid :deep(.cs-done) {
  border-color: var(--ui-primary);
  background-color: color-mix(in oklab, var(--ui-primary) 18%, var(--ui-bg));
}
</style>
