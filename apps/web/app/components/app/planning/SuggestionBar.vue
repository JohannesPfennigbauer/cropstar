<script setup lang="ts">
// How many Suggestions wait, and taking the selected or all of them. `mouseup.prevent` keeps
// the grid's selection, which the library drops on clicks elsewhere.
defineProps<{ count: number, testid: string }>()
const emit = defineEmits<{ selected: [], all: [] }>()

const { t } = useI18n()
</script>

<template>
  <div
    class="flex items-center gap-1"
    :data-testid="testid"
    @mouseup.prevent
    @touchend.prevent
  >
    <span class="text-xs whitespace-nowrap text-muted">{{ t('app.planning.suggestions.open', { count }, count) }}</span>
    <UButton
      size="xs"
      color="neutral"
      variant="outline"
      icon="i-lucide-check"
      :label="t('app.planning.suggestions.selected')"
      :title="t('app.planning.rotation.confirmSelected')"
      data-testid="confirm-selected"
      @click="emit('selected')"
    />
    <UButton
      size="xs"
      color="neutral"
      variant="outline"
      icon="i-lucide-check-check"
      :label="t('app.planning.suggestions.all')"
      :title="t('app.planning.rotation.confirmAll')"
      data-testid="confirm-all"
      @click="emit('all')"
    />
  </div>
</template>
