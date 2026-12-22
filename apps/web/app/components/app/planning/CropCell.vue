<script setup lang="ts">
import type { PlanningRow } from '~/utils/planning'
import { UNPLANNED_CODE } from '~/utils/planning'

// The Plot's Land Use; a Plot of a provisional year whose Land Use is not planned yet stands out.
defineProps<{ row: PlanningRow, value: string }>()
</script>

<template>
  <div class="flex h-full items-center truncate">
    <span
      v-if="row.plot.land_use_code === UNPLANNED_CODE"
      class="truncate font-medium text-warning italic"
      data-testid="crop-unplanned"
    >{{ value }}</span>
    <span
      v-else
      class="truncate"
    >{{ value }}</span>
  </div>
</template>
