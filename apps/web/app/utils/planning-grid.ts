import type { Component } from 'vue'

/**
 * The planning grid's own vocabulary, independent of the grid library behind it: the page
 * describes rows, columns and groups; the grid reports what the farmer changed.
 */

export interface GridColumn<Row> {
  key: string
  title: string
  /** Pixel width; the grid never sizes columns to their content. */
  width: number
  /** Stays in place while scrolling sideways: at the start, or at the end. */
  pinned?: boolean | 'end'
  align?: 'left' | 'right'
  /** The group the column belongs to. */
  group?: string
  /** The plain value: what is shown without a renderer, copied and compared. */
  value: (row: Row) => string | number | null
  /** A cell that cannot be changed, e.g. a Done Operation or a read-only role. */
  readonly?: boolean | ((row: Row) => boolean)
  /** A cell with nothing to enter, drawn hatched; by default one a `readonly` function locks. */
  hatched?: (row: Row) => boolean
  /** Explains the column; shown on hover over its header. */
  hint?: string
  /** Renders the cell; receives `row`, `value` and `column` (the column's key). */
  cell?: Component
  /** What else, besides the value, changes how the cell renders (e.g. a status). */
  cellKey?: (row: Row) => string
  /** Editing opens the page's own picker instead of a text field. */
  picker?: boolean
}

export interface GridGroup {
  key: string
  title: string
  /**
   * A narrow column in front of the group that folds it away and opens it again; without one
   * the group cannot fold.
   */
  handle?: string
}

/** One cell the farmer changed, by typing, pasting, filling or deleting. */
export interface GridChange {
  rowId: string
  column: string
  value: string | null
}

/** A cell asking for the page's picker: where it is and what was typed to open it. */
export interface GridPick {
  rowId: string
  column: string
  rect: { left: number, top: number, bottom: number, width: number }
  /** The character typed on the cell, to start the search with; empty when opened otherwise. */
  search: string
}

/** The columns shown: of a folded group only its handle. */
export function visibleColumns<Row>(columns: GridColumn<Row>[], groups: GridGroup[], folded: Set<string>): GridColumn<Row>[] {
  const byKey = new Map(groups.map(group => [group.key, group]))
  return columns.filter((column) => {
    const group = column.group ? byKey.get(column.group) : undefined
    return !group || !folded.has(group.key) || column.key === group.handle
  })
}

/** A rectangle of cells by index, inclusive: columns x..x1, rows y..y1. */
export interface GridRange {
  x: number
  y: number
  x1: number
  y1: number
}

/**
 * Where a pasted block lands, as in a spreadsheet: at the range's start, and repeated to fill a
 * larger selected range. A block larger than the range is pasted whole.
 */
export function pasteCells(block: string[][], range: GridRange): { row: number, column: number, value: string }[] {
  const lines = block.filter(line => line.length > 0)
  if (!lines.length) return []
  const height = Math.max(range.y1 - range.y + 1, lines.length)
  const width = Math.max(range.x1 - range.x + 1, Math.max(...lines.map(line => line.length)))
  const cells: { row: number, column: number, value: string }[] = []
  for (let dy = 0; dy < height; dy++) {
    const line = lines[dy % lines.length]!
    for (let dx = 0; dx < width; dx++) {
      cells.push({ row: range.y + dy, column: range.x + dx, value: line[dx % line.length]! })
    }
  }
  return cells
}
