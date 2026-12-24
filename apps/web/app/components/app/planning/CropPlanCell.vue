<script setup lang="ts">
import type { CropPlanRow } from '~/utils/crop-plan'

// A Crop Plan cell: the Land Use, the seed below it, framed as planned. A Suggestion is dashed
// and italic and says where it comes from on hover; a neutral dot marks notes, shown on hover
// too. Cells render outside the app and get plain data only.
const props = defineProps<{ row: CropPlanRow, value: string | null, column: string }>()

const parts = computed(() => (props.value ?? '').split(' · '))
const suggestion = computed(() => props.row.suggested[props.column])
const notes = computed(() => props.row.notes[props.column])
const tip = computed(() => [suggestion.value, notes.value].filter(Boolean).join('\n') || undefined)
</script>

<template>
  <div
    v-if="value"
    class="relative h-full"
    :data-tip="tip"
  >
    <div
      v-if="suggestion"
      class="cs-suggested my-1 flex h-[calc(100%-0.5rem)] items-center truncate px-1.5"
      data-testid="crop-plan-suggestion"
    >
      {{ parts[0] }}
    </div>
    <div
      v-else
      class="cs-planned my-0.5 flex h-[calc(100%-0.25rem)] flex-col justify-center px-1.5 leading-tight"
    >
      <span class="truncate">{{ parts[0] }}</span>
      <span
        v-if="parts[1]"
        class="truncate text-xs text-muted"
      >{{ parts[1] }}</span>
    </div>
    <span
      v-if="notes"
      class="absolute top-1 right-0 size-1.5 rounded-full bg-(--ui-text-dimmed)"
      data-testid="crop-plan-note"
    />
  </div>
</template>
