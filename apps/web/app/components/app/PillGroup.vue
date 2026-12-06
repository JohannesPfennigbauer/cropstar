<script setup lang="ts" generic="T extends string">
import type { Pill } from '~/utils/pills'

/** One choice out of a few, as pills: one click instead of opening a dropdown. */
defineProps<{
  items: Pill<T>[]
  label: string
  disabled?: boolean
  size?: 'sm' | 'md'
}>()
const model = defineModel<T>({ required: true })
</script>

<template>
  <div
    role="radiogroup"
    :aria-label="label"
    class="flex flex-wrap gap-1.5"
  >
    <button
      v-for="item in items"
      :key="item.value"
      type="button"
      role="radio"
      :aria-checked="model === item.value"
      :disabled="disabled"
      class="inline-flex items-center gap-1.5 rounded-full border transition-colors disabled:cursor-not-allowed disabled:opacity-60"
      :class="[size === 'sm' ? 'px-2 py-0.5 text-xs' : 'px-2.5 py-1 text-sm', model === item.value
        ? 'border-primary bg-primary/10 font-medium text-highlighted'
        : 'border-default bg-default text-toned hover:border-primary/50 hover:bg-elevated']"
      @click="model = item.value"
    >
      <UIcon
        v-if="item.icon"
        :name="item.icon"
        :class="size === 'sm' ? 'size-3' : 'size-3.5'"
        class="shrink-0"
      />
      <span
        v-if="item.dot"
        class="size-2.5 shrink-0 rounded-full"
        :class="item.dot"
      />
      {{ item.label }}
    </button>
  </div>
</template>
