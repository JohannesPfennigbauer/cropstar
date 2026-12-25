<script setup lang="ts">
// An explanation behind a small icon, so that it does not take room permanently.
defineProps<{ text: string }>()
</script>

<template>
  <UTooltip
    :text="text"
    :delay-duration="100"
    :ui="{ content: 'max-w-xs h-auto py-1.5', text: 'whitespace-normal' }"
  >
    <button
      type="button"
      class="inline-flex shrink-0 cursor-help text-dimmed hover:text-highlighted focus-visible:text-highlighted"
      :aria-label="text"
    >
      <UIcon
        name="i-lucide-info"
        class="size-3.5"
      />
    </button>
  </UTooltip>
</template>
