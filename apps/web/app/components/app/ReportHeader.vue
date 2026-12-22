<script setup lang="ts">
import type { Schemas } from '@cropstar/api-client'

// The head every report opens with: title, Farm and, for Admins, the Farm Identity.
const props = defineProps<{
  title: string
  header: Schemas['ReportHeader']
  year: number
}>()

const { t } = useI18n()

const address = computed(() => {
  const h = props.header
  const town = [h.postcode, h.town].filter(Boolean).join(' ')
  return [h.street, town].filter(Boolean).join(', ')
})
</script>

<template>
  <header class="flex flex-wrap items-end justify-between gap-4 border-b border-default pb-4">
    <div>
      <h2 class="font-display text-2xl font-semibold text-highlighted">
        {{ title }}
      </h2>
      <p class="text-sm text-muted">
        {{ t('app.cropLog.header.farm') }}: {{ header.farm_name }}
      </p>
    </div>
    <dl class="grid grid-cols-[auto_auto] gap-x-4 gap-y-0.5 text-sm">
      <template v-if="header.holder_name">
        <dt class="text-muted">
          {{ t('app.cropLog.header.holder') }}
        </dt>
        <dd data-testid="report-holder">
          {{ header.holder_name }}
        </dd>
      </template>
      <template v-if="address">
        <dt class="text-muted">
          {{ t('app.cropLog.header.address') }}
        </dt>
        <dd>{{ address }}</dd>
      </template>
      <template v-if="header.ama_farm_number">
        <dt class="text-muted">
          {{ t('app.cropLog.header.farmNumber') }}
        </dt>
        <dd class="tabular-nums">
          {{ header.ama_farm_number }}
        </dd>
      </template>
      <dt class="text-muted">
        {{ t('app.cropLog.header.harvestYear') }}
      </dt>
      <dd class="font-semibold tabular-nums">
        {{ year }}
      </dd>
    </dl>
  </header>
</template>
