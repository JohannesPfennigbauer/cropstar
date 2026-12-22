<script setup lang="ts">
import type { Schemas } from '@cropstar/api-client'

// The legal sources a fertiliser report applied, when it was produced and whether it is final.
defineProps<{
  sources: Schemas['SourceOut'][]
  year: number
  locked: boolean
}>()

const { t } = useI18n()
const { day } = useFormat()

const producedOn = day(new Date().toISOString().slice(0, 10))
</script>

<template>
  <section
    class="mt-6 border-t border-default pt-3 text-xs text-muted"
    data-testid="fertiliser-report-sources"
  >
    <h3 class="font-semibold text-default">
      {{ t('app.fertiliserReport.sourcesTitle') }}
    </h3>
    <ul class="mt-1 space-y-1">
      <li
        v-for="source in sources"
        :key="source.id"
      >
        <a
          :href="source.url"
          target="_blank"
          rel="noopener"
          class="underline decoration-dotted hover:text-primary"
        >{{ source.citation }}</a>
        · {{ t('app.fertiliserReport.retrieved', { date: day(source.retrieved_on) }) }}
        <span
          v-if="source.note"
          class="block"
        >{{ source.note }}</span>
      </li>
    </ul>
    <p class="mt-3">
      {{ t('app.fertiliserReport.footer', { date: producedOn }) }}
    </p>
    <p
      class="hidden print:block"
      data-testid="fertiliser-report-print-lock"
    >
      {{ t(locked ? 'app.reports.printLocked' : 'app.reports.printOpen', { year }) }}
    </p>
  </section>
</template>
