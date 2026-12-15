<script setup lang="ts">
/**
 * A value edited in place through a small form next to it: for what needs more than one
 * number (a choice with a reason, a cap with its source). Read-only when not editable.
 */
const props = defineProps<{
  editable: boolean
  /** What is edited, for screen readers, the tooltip and the form's title. */
  label: string
  /** Saves the form; resolves false when it did not work, and the form stays open. */
  save: () => Promise<boolean>
  /** Clears what was stated, back to what Cropstar derives; offered when given. */
  clear?: () => Promise<boolean>
}>()
const open = defineModel<boolean>('open', { default: false })

const { t } = useI18n()
const busy = ref(false)

async function run(action: () => Promise<boolean>) {
  busy.value = true
  const done = await action()
  busy.value = false
  if (done) open.value = false
}
</script>

<template>
  <UPopover
    v-if="editable"
    v-model:open="open"
    :content="{ align: 'end' }"
  >
    <button
      type="button"
      class="group inline-flex items-center gap-1 rounded px-1 text-right decoration-dotted underline-offset-4 hover:bg-elevated hover:underline focus-visible:outline-2 focus-visible:outline-primary"
      :title="t('app.inlineEdit.edit', { what: label })"
      :aria-label="t('app.inlineEdit.edit', { what: label })"
      data-testid="detail-trigger"
    >
      <slot />
      <UIcon
        name="i-lucide-pencil"
        class="size-3 shrink-0 opacity-0 transition group-hover:opacity-60 print:hidden"
      />
    </button>
    <template #content>
      <form
        class="w-72 space-y-3 p-3 text-left text-sm"
        data-testid="detail-form"
        @submit.prevent="run(props.save)"
        @keydown.escape.prevent="open = false"
      >
        <p class="font-medium text-highlighted">
          {{ label }}
        </p>
        <slot name="form" />
        <div class="flex items-center gap-2 pt-1">
          <UButton
            v-if="clear"
            size="xs"
            color="neutral"
            variant="ghost"
            :label="t('app.inlineEdit.clear')"
            :disabled="busy"
            data-testid="detail-clear"
            @click="run(clear)"
          />
          <UButton
            size="xs"
            color="neutral"
            variant="ghost"
            class="ml-auto"
            :label="t('app.tasks.cancel')"
            :disabled="busy"
            @click="open = false"
          />
          <UButton
            type="submit"
            size="xs"
            :loading="busy"
            :label="t('app.tasks.save')"
            data-testid="detail-save"
          />
        </div>
      </form>
    </template>
  </UPopover>
  <span
    v-else
    class="inline-flex items-center gap-1 px-1"
  ><slot /></span>
</template>
