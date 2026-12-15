<script setup lang="ts">
import { parseDecimal } from '~/utils/inline-edit'

/**
 * A number edited in place: click (or Enter on focus) opens an input, Enter or leaving the
 * field saves, Escape cancels. Empty clears the value. Read-only when not editable.
 */
const props = defineProps<{
  value: number | null
  /** The value as shown; '–' when empty. */
  display: string
  editable: boolean
  /** What is edited, for screen readers and the tooltip. */
  label: string
  min?: number
  max?: number
  integer?: boolean
  /** Saves the new value; resolves false when it did not work, and the input stays open. */
  save: (value: number | null) => Promise<boolean>
}>()
const editing = defineModel<boolean>('editing', { default: false })

const { t } = useI18n()
const text = ref('')
const error = ref(false)
const busy = ref(false)
const input = useTemplateRef<{ inputRef?: HTMLInputElement }>('input')

watch(editing, async (open) => {
  if (!open) return
  text.value = props.value === null ? '' : String(props.value).replace('.', ',')
  error.value = false
  await nextTick()
  input.value?.inputRef?.focus()
  input.value?.inputRef?.select()
}, { immediate: true })

function valid(value: number | null): boolean {
  if (value === null) return true
  if (Number.isNaN(value)) return false
  if (props.integer && !Number.isInteger(value)) return false
  if (props.min !== undefined && value < props.min) return false
  return props.max === undefined || value <= props.max
}

async function commit() {
  if (busy.value || !editing.value) return
  const value = parseDecimal(text.value)
  if (!valid(value)) {
    error.value = true
    return
  }
  if (value === props.value) {
    editing.value = false
    return
  }
  busy.value = true
  const saved = await props.save(value)
  busy.value = false
  if (saved) editing.value = false
  else error.value = true
}

function cancel() {
  editing.value = false
}
</script>

<template>
  <UInput
    v-if="editing"
    ref="input"
    v-model="text"
    size="xs"
    inputmode="decimal"
    class="w-20"
    :color="error ? 'error' : 'primary'"
    :highlight="error"
    :loading="busy"
    :aria-label="label"
    :aria-invalid="error"
    data-testid="inline-input"
    @keydown.enter.prevent="commit"
    @keydown.escape.prevent="cancel"
    @blur="commit"
  />
  <button
    v-else-if="editable"
    type="button"
    class="group inline-flex items-center gap-1 rounded px-1 tabular-nums decoration-dotted underline-offset-4 hover:bg-elevated hover:underline focus-visible:outline-2 focus-visible:outline-primary print:no-underline"
    :title="t('app.inlineEdit.edit', { what: label })"
    :aria-label="t('app.inlineEdit.edit', { what: label })"
    data-testid="inline-value"
    @click="editing = true"
  >
    {{ display }}
    <UIcon
      name="i-lucide-pencil"
      class="size-3 opacity-0 transition group-hover:opacity-60 print:hidden"
    />
  </button>
  <span
    v-else
    class="px-1 tabular-nums"
  >{{ display }}</span>
</template>
