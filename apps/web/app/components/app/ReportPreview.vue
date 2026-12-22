<script setup lang="ts">
// The frame of every report preview: back to the Farm, the Harvest Year and printing.
defineProps<{
  title: string
  lead?: string
  printable: boolean
  printTestid: string
}>()

const { t } = useI18n()
const localePath = useLocalePath()
const { years, selected, lockOf } = useHarvestYear()

const yearModel = computed({
  get: () => selected.value ?? undefined,
  set: (year: number | undefined) => { selected.value = year ?? null }
})
const yearItems = computed(() => years.value.map(year => ({
  label: String(year),
  value: year,
  icon: lockOf(year) ? 'i-lucide-lock' : undefined
})))

function print() {
  window.print()
}
</script>

<template>
  <div class="space-y-6">
    <div class="space-y-3 print:hidden">
      <UButton
        :to="localePath('/app/farm')"
        color="neutral"
        variant="link"
        icon="i-lucide-arrow-left"
        :label="t('app.reports.back')"
        class="px-0"
        data-testid="report-back"
      />
      <div class="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 class="text-3xl font-semibold text-highlighted">
            {{ title }}
          </h1>
          <p
            v-if="lead"
            class="mt-1 max-w-3xl text-sm text-muted"
          >
            {{ lead }}
          </p>
        </div>
        <div class="flex items-center gap-2">
          <USelect
            v-if="years.length"
            v-model="yearModel"
            :items="yearItems"
            icon="i-lucide-wheat"
            class="w-28"
            :aria-label="t('app.harvestYear.label')"
            data-testid="report-year"
          />
          <UButton
            v-if="printable"
            icon="i-lucide-printer"
            :label="t('app.reports.print')"
            :data-testid="printTestid"
            @click="print"
          />
        </div>
      </div>
    </div>
    <slot />
  </div>
</template>
