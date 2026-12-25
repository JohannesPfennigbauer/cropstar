<script setup lang="ts">
// The Harvest Year the app shows, stepped through by arrows; Admins lock and unlock it here.
const { t } = useI18n()
const api = useApi()
const toast = useToast()
const { farm, membership } = useAuth()
const { years, selected, load, lockOf } = useHarvestYear()
const { moment } = useFormat()

// USelect speaks undefined for "nothing selected"; the shared state uses null.
const model = computed({
  get: () => selected.value ?? undefined,
  set: (year: number | undefined) => { selected.value = year ?? null }
})

const items = computed(() => years.value.map(year => ({
  label: String(year),
  value: year,
  icon: lockOf(year) ? 'i-lucide-lock' : undefined
})))

// `years` runs from the latest backwards; the arrows step to existing years only.
const index = computed(() => selected.value === null ? -1 : years.value.indexOf(selected.value))
const earlier = computed(() => index.value < 0 ? undefined : years.value[index.value + 1])
const later = computed(() => years.value[index.value - 1])

const lock = computed(() => lockOf(selected.value))
const isAdmin = computed(() => membership.value?.role === 'admin')
const lockInfo = computed(() => lock.value
  ? t('app.harvestYear.lockedBy', { person: lock.value.locked_by?.name ?? t('app.tasks.formerMember'), date: moment(lock.value.locked_at) })
  : '')

const confirming = ref(false)
const busy = ref(false)

async function toggle() {
  const year = selected.value
  if (!farm.value || year === null) return
  const unlocking = Boolean(lock.value)
  busy.value = true
  const params = { params: { path: { farm_id: farm.value.id, year } } }
  const { data } = unlocking
    ? await api.DELETE('/api/farms/{farm_id}/harvest-years/{year}/lock', params)
    : await api.PUT('/api/farms/{farm_id}/harvest-years/{year}/lock', params)
  busy.value = false
  confirming.value = false
  if (!data) {
    toast.add({ title: t('app.errors.unknown'), color: 'error', icon: 'i-lucide-circle-alert' })
    return
  }
  await load()
  // Views of the year show what may now be changed.
  await refreshNuxtData()
  toast.add({
    title: t(unlocking ? 'app.harvestYear.didUnlock' : 'app.harvestYear.didLock', { year }),
    color: 'success',
    icon: unlocking ? 'i-lucide-lock-open' : 'i-lucide-lock'
  })
}
</script>

<template>
  <div
    v-if="years.length"
    class="flex items-center"
  >
    <UButton
      color="neutral"
      variant="ghost"
      size="xs"
      icon="i-lucide-chevron-left"
      :disabled="earlier === undefined"
      :aria-label="t('app.harvestYear.earlier')"
      :title="t('app.harvestYear.earlier')"
      data-testid="harvest-year-earlier"
      @click="model = earlier"
    />
    <USelect
      v-model="model"
      :items="items"
      :icon="lock ? 'i-lucide-lock' : 'i-lucide-wheat'"
      size="sm"
      class="w-28"
      :aria-label="t('app.harvestYear.label')"
      :title="lock ? t('app.harvestYear.lockedTitle') : t('app.harvestYear.label')"
      data-testid="harvest-year"
    />
    <UButton
      color="neutral"
      variant="ghost"
      size="xs"
      icon="i-lucide-chevron-right"
      :disabled="later === undefined"
      :aria-label="t('app.harvestYear.later')"
      :title="t('app.harvestYear.later')"
      data-testid="harvest-year-later"
      @click="model = later"
    />
    <UTooltip
      v-if="isAdmin"
      :text="lock ? `${lockInfo} · ${t('app.harvestYear.unlock', { year: selected })}` : t('app.harvestYear.lock', { year: selected })"
    >
      <UButton
        color="neutral"
        :variant="lock ? 'soft' : 'ghost'"
        size="xs"
        :icon="lock ? 'i-lucide-lock' : 'i-lucide-lock-open'"
        :aria-label="t(lock ? 'app.harvestYear.unlock' : 'app.harvestYear.lock', { year: selected })"
        :data-testid="lock ? 'unlock-year' : 'lock-year'"
        @click="confirming = true"
      />
    </UTooltip>

    <UModal
      v-model:open="confirming"
      :title="t(lock ? 'app.harvestYear.unlock' : 'app.harvestYear.lock', { year: selected })"
      :description="lock ? `${lockInfo} ${t('app.harvestYear.confirmUnlock')}` : t('app.harvestYear.confirmLock')"
    >
      <template #footer>
        <div class="flex w-full justify-end gap-2">
          <UButton
            color="neutral"
            variant="ghost"
            :label="t('app.tasks.cancel')"
            @click="confirming = false"
          />
          <UButton
            :icon="lock ? 'i-lucide-lock-open' : 'i-lucide-lock'"
            :label="lock ? t('app.harvestYear.unlockShort') : t('app.harvestYear.lockShort')"
            :loading="busy"
            data-testid="confirm-lock"
            @click="toggle"
          />
        </div>
      </template>
    </UModal>
  </div>
</template>
