<script setup lang="ts">
import type { FertilisationRow } from '~/utils/fertilisation-plan'

// A figure of the fertilisation mode: assumptions in italics, what cannot be assessed or goes
// beyond what is allowed in the warning colour, the derivation on hover.
const props = defineProps<{ row: FertilisationRow, value: string | null, column: string }>()

const cell = computed(() => props.row.figures[props.column])
</script>

<template>
  <div
    v-if="cell"
    class="flex h-full items-center justify-end tabular-nums"
    :class="[cell.assumed && 'text-muted italic', cell.warn && 'text-warning']"
    :data-tip="cell.tip || undefined"
    :data-action="cell.details && row.editableDetails ? 'details' : undefined"
    :data-row="row.id"
    :data-testid="`balance-${column}`"
  >
    {{ cell.text }}
  </div>
</template>
