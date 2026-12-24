<script setup lang="ts">
import type { FertilisationColumn, FertilisationRow } from '~/utils/fertilisation-plan'

// A cell of the fertilisation mode: assumptions in italics, what is missing or goes beyond what
// is allowed in the warning colour, the derivation on hover.
const props = defineProps<{ row: FertilisationRow, value: string | null, column: string }>()

const cell = computed(() => props.row.figures[props.column as FertilisationColumn])
const left = computed(() => ['note', 'reason', 'variant', 'capSource', 'legume', 'level', 'coverCrop'].includes(props.column))
const stub = computed(() => props.column.endsWith('Stub'))
</script>

<template>
  <div
    v-if="cell"
    class="flex h-full items-center tabular-nums"
    :class="[stub ? 'justify-center text-[0.5rem]' : left ? 'justify-start' : 'justify-end', cell.assumed && 'text-muted italic', cell.muted && 'text-muted', cell.warn && 'text-warning']"
    :data-tip="cell.tip || undefined"
    :data-testid="`balance-${column}`"
  >
    <span :class="!stub && 'truncate'">{{ cell.text }}</span>
  </div>
</template>
