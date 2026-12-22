<script setup lang="ts">
// The mode's help, out of the way until asked for.
const { t } = useI18n()
</script>

<template>
  <UPopover :content="{ align: 'end' }">
    <UButton
      size="xs"
      color="neutral"
      variant="ghost"
      icon="i-lucide-circle-help"
      :aria-label="t('app.planning.help.label')"
      :title="t('app.planning.help.label')"
      data-testid="planning-help"
    />
    <template #content>
      <div
        class="max-w-sm space-y-2 p-3 text-xs text-toned"
        data-testid="planning-help-text"
      >
        <slot />
        <p>{{ t('app.planning.help.keys') }}</p>
      </div>
    </template>
  </UPopover>
</template>
