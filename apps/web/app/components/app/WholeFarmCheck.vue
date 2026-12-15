<script setup lang="ts">
import type { Schemas } from '@cropstar/api-client'
import { citationText, kgN } from '~/utils/fertiliser-report'

// One whole-farm check: "kg : ha = kg/ha", the limit, and met / exceeded / not assessable.
const props = defineProps<{
  check: Schemas['CheckOut']
  title: string
  areaHa: number
  sources: Schemas['SourceOut'][]
}>()

const { t, locale } = useI18n()
const { decimal } = useFormat()

const kg = (value: number) => kgN(value, locale.value)
const reasons = computed(() => props.check.missing.map(what => t(`app.fertiliserReport.missing.${what}`)).join(', '))
</script>

<template>
  <div
    class="mt-2 max-w-4xl rounded-md border border-default px-3 py-2 text-sm print:max-w-none print:border-0 print:px-0"
    :data-testid="`check-${check.limit}`"
  >
    <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
      <span class="font-medium">{{ title }}</span>
      <span
        v-if="check.result === 'met'"
        class="font-medium text-success"
        data-testid="check-result"
      >{{ t('app.fertiliserReport.wholeFarm.met') }}</span>
      <span
        v-else-if="check.result === 'exceeded'"
        class="font-medium text-error"
        data-testid="check-result"
      >{{ t('app.fertiliserReport.wholeFarm.exceededBy', { kg: kg(check.exceeded_by ?? 0) }) }}</span>
      <span
        v-else
        class="font-medium text-warning"
        data-testid="check-result"
      >{{ t('app.fertiliserReport.wholeFarm.notAssessable', { reasons }) }}</span>
    </div>
    <p
      v-if="check.kg !== null && check.per_ha !== null"
      class="tabular-nums text-muted"
    >
      {{ kg(check.kg) }} kg N : {{ decimal(areaHa) }} ha = {{ kg(check.per_ha) }} kg N/ha
      <template v-if="check.limit_kg_n_per_ha !== null">
        · {{ t('app.fertiliserReport.wholeFarm.limit', { kg: kg(check.limit_kg_n_per_ha) }) }}
      </template>
    </p>
    <p
      v-else-if="check.limit_kg_n_per_ha !== null"
      class="text-muted"
    >
      {{ t('app.fertiliserReport.wholeFarm.limit', { kg: kg(check.limit_kg_n_per_ha) }) }}
    </p>
    <p
      v-if="check.citation"
      class="text-xs text-muted"
    >
      {{ citationText(check.citation, sources) }}
    </p>
  </div>
</template>
