<script setup lang="ts">
import { figureText, kgN } from '~/utils/fertiliser-report'
import type { Figure } from '~/utils/fertiliser-report'

/** A figure of the balance: its value, or "–" with why it cannot be assessed. */
const props = defineProps<{ figure: Figure, exceededBy?: number | null }>()

const { t, locale } = useI18n()
const intlLocale = computed(() => locale.value === 'en' ? 'en-GB' : 'de-AT')
const text = computed(() => figureText(props.figure, intlLocale.value))
const why = computed(() => props.figure.missing.map(m => t(`app.fertiliserReport.missing.${m}`)).join(' · '))
</script>

<template>
  <span v-if="text !== null">{{ text }}</span>
  <UTooltip
    v-else
    :text="why"
  >
    <span
      class="inline-flex items-center gap-1 text-warning"
      :aria-label="`${t('app.fertiliserReport.notAssessable')}: ${why}`"
      data-testid="not-assessable"
    >
      –
      <UIcon
        name="i-lucide-circle-help"
        class="size-3.5 print:hidden"
      />
    </span>
  </UTooltip>
  <UBadge
    v-if="exceededBy !== undefined && exceededBy !== null"
    color="warning"
    variant="subtle"
    size="sm"
    class="ml-1"
    :label="`+${kgN(exceededBy, intlLocale)}`"
    :title="t('app.fertiliserReport.exceeded', { n: kgN(exceededBy, intlLocale) })"
    data-testid="exceeded"
  />
</template>
