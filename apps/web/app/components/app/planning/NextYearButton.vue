<script setup lang="ts">
// Starts the next Harvest Year provisionally from this year's Plots and their Crop Plan.
const props = defineProps<{ farmId: string, year: number }>()

const emit = defineEmits<{ created: [year: number] }>()

const { t } = useI18n()
const api = useApi()
const toast = useToast()

const open = ref(false)
const busy = ref(false)
const next = computed(() => props.year + 1)

async function create() {
  busy.value = true
  const { data } = await api.POST('/api/farms/{farm_id}/harvest-years/{year}/next', {
    params: { path: { farm_id: props.farmId, year: props.year } }
  })
  busy.value = false
  if (!data) {
    toast.add({ title: t('app.planning.nextYear.failed'), color: 'error', icon: 'i-lucide-circle-alert' })
    return
  }
  open.value = false
  toast.add({
    title: t('app.planning.nextYear.created', { year: data.harvest_year, plots: data.plots }),
    description: data.unplanned ? t('app.planning.nextYear.unplanned', { count: data.unplanned }, data.unplanned) : undefined,
    color: 'success',
    icon: 'i-lucide-check'
  })
  emit('created', data.harvest_year)
}
</script>

<template>
  <UModal
    v-model:open="open"
    :title="t('app.planning.nextYear.title', { year: next })"
  >
    <UButton
      size="xs"
      color="neutral"
      variant="outline"
      icon="i-lucide-calendar-plus"
      :label="String(next)"
      :title="t('app.planning.nextYear.button', { year: next })"
      :aria-label="t('app.planning.nextYear.button', { year: next })"
      data-testid="create-next-year"
    />
    <template #body>
      <div class="space-y-2 text-sm">
        <p>{{ t('app.planning.nextYear.explain', { year: next, from: year }) }}</p>
        <p class="text-muted">
          {{ t('app.planning.nextYear.upload') }}
        </p>
      </div>
    </template>
    <template #footer>
      <div class="flex justify-end gap-2">
        <UButton
          color="neutral"
          variant="ghost"
          :label="t('app.planning.nextYear.cancel')"
          @click="open = false"
        />
        <UButton
          :loading="busy"
          :label="t('app.planning.nextYear.confirm')"
          data-testid="confirm-next-year"
          @click="create"
        />
      </div>
    </template>
  </UModal>
</template>
