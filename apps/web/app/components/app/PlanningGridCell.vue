<script setup lang="ts">
import type { Component } from 'vue'

// Adapts the grid library's cell props to the page's cell components: `row`, `value` and the
// column's key.
// The library passes many more props; none of them may fall through to the page's cell.
defineOptions({ inheritAttrs: false })

const props = defineProps<{
  model: Record<string, unknown>
  prop: string
  cell: Component
}>()

const row = computed(() => props.model.__row)
const value = computed(() => props.model[props.prop])
</script>

<template>
  <component
    :is="cell"
    v-if="row"
    :row="row"
    :value="value"
    :column="prop"
  />
</template>
