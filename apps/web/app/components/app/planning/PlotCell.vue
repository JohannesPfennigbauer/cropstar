<script setup lang="ts">
import type { PlanningRow } from '~/utils/planning'

// Field.Plot, with the Field's name below to help find it.
defineProps<{ row: PlanningRow, value: string }>()
</script>

<template>
  <div class="flex h-full flex-col justify-center leading-tight">
    <span class="tabular-nums">{{ value }}</span>
    <span
      v-if="row.plot.field.name"
      class="truncate text-xs text-muted"
      :title="row.plot.field.name"
    >{{ row.plot.field.name }}</span>
  </div>
</template>
