<script setup lang="ts">
import type { Schemas } from '@cropstar/api-client'

// The Farm Year Settings a fertiliser report applied, in one line for screen and printout.
const props = defineProps<{
  settings: Schemas['FertiliserReportOut']['settings']
  year: number
}>()

const { t } = useI18n()
const localePath = useLocalePath()

const line = computed(() => {
  const s = props.settings
  const yesNo = (value: boolean | null | undefined, yes: string, no: string) =>
    value === null || value === undefined ? t('app.fertiliserReport.settingsUnstated', { what: yes }) : value ? yes : no
  return [
    yesNo(s.organic, t('app.fertiliserReport.settingsOrganic'), t('app.fertiliserReport.settingsConventional')),
    s.oepul_measures.length ? t('app.fertiliserReport.settingsOepul', { measures: s.oepul_measures.join(', ') }) : t('app.fertiliserReport.settingsNoOepul'),
    yesNo(s.irrigates, t('app.fertiliserReport.settingsIrrigates'), t('app.fertiliserReport.settingsNoIrrigation')),
    yesNo(s.keeps_animals, t('app.fertiliserReport.settingsAnimals'), t('app.fertiliserReport.settingsNoAnimals'))
  ].join(' · ')
})
</script>

<template>
  <p
    class="text-xs text-muted"
    data-testid="fertiliser-report-settings"
  >
    {{ t('app.fertiliserReport.settingsTitle', { year }) }}: {{ line }}
    <ULink
      :to="localePath('/app/farm')"
      class="ml-1 underline decoration-dotted hover:text-primary print:hidden"
    >{{ t('app.fertiliserReport.settingsEdit') }}</ULink>
  </p>
</template>
