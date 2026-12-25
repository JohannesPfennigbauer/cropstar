<script setup lang="ts">
// A card's heading on the Farm page: the explanation waits behind an icon, actions stand beside.
defineProps<{ title: string, hint?: string }>()
</script>

<template>
  <div class="flex min-h-6 items-center justify-between gap-2 not-last:mb-3">
    <h3 class="flex min-w-0 items-center gap-1 font-semibold text-highlighted">
      {{ title }}
      <AppInfoHint
        v-if="hint"
        :text="hint"
      />
    </h3>
    <div class="flex shrink-0 items-center gap-1">
      <slot />
    </div>
  </div>
</template>
