<script setup lang="ts">
import type { OperationRow } from '~/utils/operations-plan'

// One Operation: its type, below the telling detail and week. A Suggestion is dashed with "+" to
// take it, a planned one framed, a Done one filled with a tick.
// Buttons only carry `data-action`: the mode listens, as cells render outside the app.
const props = defineProps<{ row: OperationRow, value: string | null, column: string }>()

const index = computed(() => Number(props.column.slice('op-'.length)))
const op = computed(() => props.row.cells[index.value])
</script>

<template>
  <div
    v-if="op"
    class="group relative flex h-full items-center gap-1"
    :data-tip="op.tip || undefined"
    :data-testid="op.suggestion ? 'operation-suggestion' : 'operation-cell'"
  >
    <button
      v-if="row.editable"
      type="button"
      class="absolute top-1/2 -left-1.5 z-10 flex size-4 -translate-y-1/2 cursor-pointer items-center justify-center rounded-full border border-(--ui-primary) bg-(--ui-bg) text-xs leading-none text-(--ui-primary) opacity-0 group-hover:opacity-100 focus:opacity-100"
      :aria-label="row.actions.insert"
      :title="row.actions.insert"
      data-action="insert"
      :data-row="row.id"
      :data-index="index"
    >
      +
    </button>
    <div
      class="min-w-0 flex-1 px-1.5 py-0.5 leading-tight"
      :class="op.suggestion ? 'cs-suggested' : op.done ? 'cs-done' : 'cs-planned'"
    >
      <span class="block truncate">{{ op.title }}</span>
      <span class="block truncate text-xs text-muted">{{ [op.detail, op.week].filter(Boolean).join(' · ') }}</span>
    </div>
    <button
      v-if="row.editable && !op.done"
      type="button"
      class="hidden shrink-0 cursor-pointer text-(--ui-text-dimmed) group-hover:block hover:text-(--ui-primary)"
      :aria-label="row.actions.edit"
      :title="row.actions.edit"
      data-action="edit"
      :data-row="row.id"
      :data-index="index"
    >
      <svg
        viewBox="0 0 24 24"
        class="size-3.5"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      ><path d="M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z" /></svg>
    </button>
    <button
      v-if="row.editable && op.suggestion"
      type="button"
      class="mr-0.5 shrink-0 cursor-pointer text-(--ui-text-dimmed) hover:text-(--ui-primary)"
      :aria-label="row.actions.confirm"
      :title="row.actions.confirm"
      data-action="confirm"
      :data-row="row.id"
      :data-index="index"
    >
      <svg
        viewBox="0 0 24 24"
        class="size-4"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      ><path d="M12 5v14M5 12h14" /></svg>
    </button>
    <button
      v-else-if="!op.suggestion && (row.editable || op.done)"
      type="button"
      class="mr-0.5 shrink-0"
      :class="[
        op.done ? 'text-(--ui-primary)' : 'text-(--ui-text-dimmed) opacity-50 group-hover:opacity-100 hover:text-(--ui-primary)',
        row.editable ? 'cursor-pointer' : 'pointer-events-none'
      ]"
      :aria-label="op.done ? row.actions.untick : row.actions.tick"
      :title="op.done ? row.actions.untick : row.actions.tick"
      :aria-pressed="op.done"
      data-action="tick"
      :data-row="row.id"
      :data-index="index"
    >
      <svg
        viewBox="0 0 24 24"
        class="size-4"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <circle
          cx="12"
          cy="12"
          :r="op.done ? 10 : 9"
          :fill="op.done ? 'currentColor' : 'none'"
        />
        <path
          v-if="op.done"
          d="m7.5 12.5 3 3 6-6.5"
          stroke="var(--ui-bg)"
        />
      </svg>
    </button>
  </div>
  <div
    v-else-if="row.editable && index === row.cells.length"
    class="flex h-full items-center justify-center"
  >
    <button
      type="button"
      class="size-6 cursor-pointer rounded-md leading-none text-(--ui-text-dimmed) hover:bg-elevated hover:text-(--ui-primary)"
      :aria-label="row.actions.add"
      :title="row.actions.add"
      data-action="add"
      :data-row="row.id"
      :data-index="index"
    >
      +
    </button>
  </div>
</template>
