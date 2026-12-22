<script setup lang="ts">
import type { OperationGrid } from '~/composables/useOperationGrid'

// The editor and the tick popover of the Operation grid. Closing them gives the keyboard back.
const props = defineProps<{ operations: OperationGrid }>()
const emit = defineEmits<{ closed: [] }>()

const { t } = useI18n()

// The day proposed, which can be changed before confirming.
const date = ref('')
watch(() => props.operations.ticking, (ticking) => {
  date.value = ticking?.date ?? ''
}, { immediate: true })

watch(() => Boolean(props.operations.editing || props.operations.ticking), (open) => {
  if (!open) nextTick(() => emit('closed'))
})
</script>

<template>
  <AppPlanningCellPopover
    v-if="operations.editing"
    :rect="operations.editing.rect"
    :width="380"
    @close="operations.close"
  >
    <AppPlanningOperationEditor
      :harvest-year="operations.year"
      :initial="operations.editing.initial"
      :neighbours="operations.editing.neighbours"
      :existing="Boolean(operations.editing.operation)"
      :fixed-type="operations.only === 'fertilisation'"
      @save="operations.save"
      @remove="operations.remove"
    />
  </AppPlanningCellPopover>
  <AppPlanningCellPopover
    v-if="operations.ticking"
    :rect="operations.ticking.rect"
    :width="240"
    @close="operations.close"
  >
    <form
      class="flex items-end gap-2"
      data-testid="tick-popover"
      @submit.prevent="operations.setDone(operations.ticking.operation, true, date || null)"
    >
      <UFormField
        :label="t('app.planning.operations.doneDate')"
        size="sm"
        class="min-w-0 flex-1"
      >
        <UInput
          v-model="date"
          type="date"
          autofocus
          data-testid="tick-date"
        />
      </UFormField>
      <UButton
        type="submit"
        size="sm"
        icon="i-lucide-check"
        :label="t('app.planning.operations.done')"
        data-testid="tick-confirm"
      />
    </form>
  </AppPlanningCellPopover>
</template>
