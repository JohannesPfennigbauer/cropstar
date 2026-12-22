/**
 * The edit model of the Planning page: what the farmer changes in the grid becomes one batch
 * of domain edits together with the batch that undoes it, and a history to step through them.
 * Pure: the page sends the batches and keeps the state.
 */

/** A change of one thing, from its value before to its value after. */
export interface Change<Key, Value> {
  key: Key
  before: Value
  after: Value
}

export interface Batch<Edit> {
  edits: Edit[]
  inverse: Edit[]
}

/**
 * The batch for a set of changes: one edit per changed key (the last change of a key wins),
 * unchanged keys left out, and the inverse restoring every value it had before.
 */
export function batchOf<Key, Value, Edit>(
  changes: Change<Key, Value>[],
  keyId: (key: Key) => string,
  same: (a: Value, b: Value) => boolean,
  toEdit: (key: Key, value: Value) => Edit
): Batch<Edit> {
  const byKey = new Map<string, Change<Key, Value>>()
  for (const change of changes) {
    const id = keyId(change.key)
    const first = byKey.get(id)
    byKey.set(id, { key: change.key, before: first ? first.before : change.before, after: change.after })
  }
  const effective = [...byKey.values()].filter(change => !same(change.before, change.after))
  return {
    edits: effective.map(change => toEdit(change.key, change.after)),
    inverse: effective.map(change => toEdit(change.key, change.before))
  }
}

/** Undo and redo over applied batches; a new batch after an undo drops what could be redone. */
export class EditHistory<Edit> {
  private done: Batch<Edit>[] = []
  private undone: Batch<Edit>[] = []

  constructor(private readonly limit = 100) {}

  record(batch: Batch<Edit>): void {
    if (!batch.edits.length) return
    this.done.push(batch)
    if (this.done.length > this.limit) this.done.shift()
    this.undone = []
  }

  /** The edits that undo the last batch, which then becomes redoable. */
  undo(): Edit[] | null {
    const batch = this.done.pop()
    if (!batch) return null
    this.undone.push(batch)
    return batch.inverse
  }

  /** The edits of the last undone batch, which then becomes undoable again. */
  redo(): Edit[] | null {
    const batch = this.undone.pop()
    if (!batch) return null
    this.done.push(batch)
    return batch.edits
  }

  get canUndo(): boolean {
    return this.done.length > 0
  }

  get canRedo(): boolean {
    return this.undone.length > 0
  }
}
