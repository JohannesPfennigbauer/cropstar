<script setup lang="ts">
import type { CropPlanRow } from '~/utils/crop-plan'

// The Standard Rotation a Plot follows; without its own, the Farm's default in grey.
defineProps<{ row: CropPlanRow, value: string | null }>()
</script>

<template>
  <div class="flex h-full items-center truncate">
    <span
      v-if="value"
      class="truncate"
    >{{ value }}</span>
    <span
      v-else-if="row.defaultRotation"
      class="truncate text-dimmed italic"
    >{{ row.defaultRotation }}</span>
  </div>
</template>
