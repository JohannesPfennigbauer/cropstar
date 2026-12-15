<script setup lang="ts">
import { citationText, kgN } from '~/utils/fertiliser-report'
import type { BalanceRow, Citation, Figure, Source } from '~/utils/fertiliser-report'
import { plotNumbers } from '~/utils/crop-log'

/** How one Plot's balance comes about: every figure with its inputs, rule and legal source. */
const props = defineProps<{ row: BalanceRow, sources: Source[] }>()
defineEmits<{ openTask: [taskId: string] }>()

const { t, locale } = useI18n()
const { decimal } = useFormat()

const intlLocale = computed(() => locale.value === 'en' ? 'en-GB' : 'de-AT')

function n(value: number | null): string {
  return value === null ? '–' : kgN(value, intlLocale.value)
}

function cite(citation: Citation | null): string | null {
  return citation ? citationText(citation, props.sources) : null
}

function why(figure: Figure): string {
  return figure.missing.map(m => t(`app.fertiliserReport.missing.${m}`)).join(' · ')
}

function percent(share: number): string {
  return decimal(Math.round(share * 1000) / 10)
}

const cropBasis = computed(() => {
  const row = props.row
  if (row.crop?.basis === 'crude_protein' && row.crude_protein_percent !== null) {
    return t('app.fertiliserReport.explanation.cropFromProtein', { protein: decimal(row.crude_protein_percent) })
  }
  if (row.crop?.basis === 'chosen') return t('app.fertiliserReport.explanation.cropChosen')
  if (row.crop?.basis === 'entered_cap') {
    return t('app.fertiliserReport.explanation.cropEntered', { source: row.details.cap_source ?? '' })
  }
  return t('app.fertiliserReport.explanation.cropFromLandUse', { code: row.plot.land_use_code })
})

const levelBasis = computed(() => {
  const row = props.row
  if (row.yield_level_basis === 'chosen') {
    return t('app.fertiliserReport.levelChosen', { reason: row.details.yield_level_reason ?? '' })
  }
  if (row.yield_level_basis === 'ackerzahl') return t('app.fertiliserReport.levelAckerzahl')
  return t('app.fertiliserReport.explanation.rules.yield_bands')
})

const steps = computed(() => {
  const row = props.row
  const detail = row.removal_detail
  const removal = (() => {
    if (detail.basis === 'factor' && row.yield_t_per_ha !== null && detail.factor_kg_n_per_t !== null) {
      return t('app.fertiliserReport.explanation.removalFactor', { yield: decimal(row.yield_t_per_ha), factor: decimal(detail.factor_kg_n_per_t) })
    }
    if (detail.basis === 'matrix' && row.yield_t_per_ha !== null && detail.factor_kg_n_per_t !== null && detail.cell) {
      return t('app.fertiliserReport.explanation.removalMatrix', {
        yield: decimal(row.yield_t_per_ha),
        factor: decimal(detail.factor_kg_n_per_t),
        protein: decimal(detail.cell.crude_protein_percent),
        moisture: decimal(detail.cell.moisture_percent)
      })
    }
    if (detail.basis === 'cap') return t('app.fertiliserReport.explanation.removalCap')
    if (detail.basis === 'forage_cap') return t('app.fertiliserReport.explanation.removalForageCap')
    if (detail.basis === 'oepul16_demand') return t('app.fertiliserReport.explanation.removalDemand')
    return null
  })()
  return [
    { key: 'cap', label: t('app.fertiliserReport.explanation.cap'), figure: row.cap, lines: [] as string[] },
    {
      key: 'credit',
      label: t('app.fertiliserReport.explanation.credit'),
      figure: row.credit,
      lines: row.credit_parts.map((part) => {
        if (!part.predecessor) {
          const how = part.basis === 'cover_crop' ? 'creditCoverCrop' : 'creditChosen'
          return `${t(`app.fertiliserReport.explanation.${how}`)}: ${part.label ?? ''} → ${n(part.credit)} kg N/ha`
        }
        const where = t('app.fertiliserReport.explanation.creditPart', {
          year: part.predecessor.harvest_year,
          plot: plotNumbers([{ field_number: part.predecessor.field_number, number: part.predecessor.plot_number }]),
          landUse: part.predecessor.land_use_name,
          share: percent(part.predecessor.share)
        })
        if (part.basis === 'same_perennial') return `${where}: ${t('app.fertiliserReport.explanation.creditSamePerennial')}`
        const dm = part.dry_matter_t_per_ha !== null
          ? ` (${t('app.fertiliserReport.explanation.creditDryMatter', { dm: decimal(part.dry_matter_t_per_ha) })})`
          : ''
        return part.label ? `${where}: ${part.label}${dm} → ${n(part.credit)} kg N/ha` : where
      })
    },
    {
      key: 'carry',
      label: t('app.fertiliserReport.explanation.carry'),
      figure: row.carry,
      lines: [
        ...(row.carry_basis ? [t(`app.fertiliserReport.carryBasis.${row.carry_basis}`)] : []),
        ...row.carry_parts.map(part => t('app.fertiliserReport.explanation.carryPart', {
          year: part.predecessor.harvest_year,
          plot: plotNumbers([{ field_number: part.predecessor.field_number, number: part.predecessor.plot_number }]),
          landUse: part.predecessor.land_use_name,
          share: percent(part.predecessor.share),
          balance: n(part.balance),
          carried: n(part.carried)
        })),
        ...(row.carry_factor !== null && row.carry_threshold !== null
          ? [t(`app.fertiliserReport.explanation.${row.carry_cap === null ? 'carryFactorNoCap' : 'carryFactor'}`, {
              factor: decimal(row.carry_factor * 100),
              threshold: n(row.carry_threshold),
              cap: n(row.carry_cap)
            })]
          : [])
      ]
    },
    { key: 'allowed', label: t('app.fertiliserReport.explanation.allowed'), figure: row.allowed, lines: [] },
    {
      key: 'applied',
      label: t('app.fertiliserReport.explanation.applied'),
      figure: row.applied,
      lines: row.applied_parts.length
        ? row.applied_parts.map((part) => {
            const amount = part.amount !== null ? decimal(part.amount) : '–'
            const unit = part.unit ? t(`app.cropLog.units.${part.unit}`) : ''
            const name = part.farm_input?.name ?? '–'
            if (part.basis === 'legal_factors' && part.total_n !== null && part.application_loss !== null && part.annual_availability !== null) {
              return `${name}: ${t('app.fertiliserReport.explanation.appliedLegal', {
                amount,
                unit,
                total: n(part.total_n),
                loss: decimal(part.application_loss * 100),
                availability: decimal(part.annual_availability * 100),
                effective: n(part.effective_n)
              })}`
            }
            if (part.basis === 'farm_input') {
              return `${name}: ${t('app.fertiliserReport.explanation.appliedFarmInput', { amount, unit, effective: n(part.effective_n) })}`
            }
            return `${name}: ${amount} ${unit}`
          })
        : [t('app.fertiliserReport.explanation.noFertilisation')]
    },
    { key: 'removal', label: t('app.fertiliserReport.explanation.removal'), figure: row.removal, lines: removal ? [removal] : [] },
    { key: 'balance', label: t('app.fertiliserReport.explanation.balance'), figure: row.balance_per_ha, lines: [] },
    {
      key: 'balancePlot',
      label: t('app.fertiliserReport.explanation.balancePlot', { area: decimal(row.plot.declared_area_ha) }),
      figure: row.balance_per_plot,
      lines: []
    }
  ]
})
</script>

<template>
  <div
    class="space-y-3 text-sm"
    data-testid="balance-explanation"
  >
    <dl class="grid gap-x-4 gap-y-1 sm:grid-cols-[12rem_1fr]">
      <dt class="text-muted">
        {{ t('app.fertiliserReport.explanation.crop') }}
      </dt>
      <dd>
        <template v-if="row.crop">
          {{ row.crop.label }} ·
          <span class="text-muted">{{ cropBasis }}</span>
        </template>
        <span v-else>–</span>
      </dd>
      <dt class="text-muted">
        {{ t('app.fertiliserReport.explanation.area') }}
      </dt>
      <dd>
        <template v-if="row.area_type">
          {{ t(`app.fertiliserReport.areaTypes.${row.area_type}`) }}
          <span
            v-if="row.plot.kg_number"
            class="text-muted"
          >· {{ t('app.fertiliserReport.explanation.areaKg', { kg: row.plot.kg_number }) }}</span>
          <span
            v-if="cite(row.area_citation)"
            class="block text-xs text-muted"
          >{{ cite(row.area_citation) }}</span>
        </template>
        <span v-else>–</span>
      </dd>
      <dt class="text-muted">
        {{ t('app.fertiliserReport.explanation.harvest') }}
      </dt>
      <dd>
        <span v-if="!row.harvests.length">–</span>
        <span
          v-for="harvest in row.harvests"
          :key="harvest.operation_id"
          class="mr-3 inline-flex items-center gap-1"
        >
          {{ harvest.yield_t_per_ha !== null ? t('app.fertiliserReport.explanation.harvestLine', { yield: decimal(harvest.yield_t_per_ha) }) : '–' }}
          <span
            v-if="harvest.moisture_percent !== null"
            class="text-muted"
          >· {{ t('app.fertiliserReport.explanation.moisture', { n: decimal(harvest.moisture_percent) }) }}</span>
          <span
            v-if="harvest.crude_protein_percent !== null"
            class="text-muted"
          >· {{ t('app.fertiliserReport.explanation.protein', { n: decimal(harvest.crude_protein_percent) }) }}</span>
          <UButton
            size="xs"
            color="neutral"
            variant="ghost"
            icon="i-lucide-pencil"
            :aria-label="t('app.fertiliserReport.fix.task')"
            class="print:hidden"
            @click="$emit('openTask', harvest.task_id)"
          />
        </span>
      </dd>
      <template v-if="row.yield_level">
        <dt class="text-muted">
          {{ t('app.fertiliserReport.explanation.levelTitle') }}
        </dt>
        <dd>
          {{ t(`app.fertiliserReport.levels.${row.yield_level}`) }}
          <span class="block text-xs text-muted">{{ levelBasis }}</span>
          <span
            v-if="row.yield_level_unverified"
            class="block text-xs text-warning"
          >{{ t('app.fertiliserReport.levelUnverified') }}</span>
        </dd>
      </template>
    </dl>

    <ol class="space-y-2 border-t border-default pt-3">
      <li
        v-for="step in steps"
        :key="step.key"
        :data-testid="`explanation-${step.key}`"
      >
        <div class="flex flex-wrap items-baseline justify-between gap-2">
          <span class="font-medium text-default">{{ step.label }}</span>
          <span
            v-if="step.figure.value !== null"
            class="font-semibold tabular-nums"
          >{{ n(step.figure.value) }}</span>
          <span
            v-else
            class="text-warning"
          >{{ t('app.fertiliserReport.notAssessable') }}</span>
        </div>
        <ul
          v-if="step.lines.length"
          class="mt-0.5 list-inside list-disc text-xs text-muted"
        >
          <li
            v-for="(line, index) in step.lines"
            :key="index"
          >
            {{ line }}
          </li>
        </ul>
        <p
          v-if="step.figure.value === null && step.figure.missing.length"
          class="mt-0.5 text-xs text-warning"
        >
          {{ why(step.figure) }}
        </p>
        <p
          v-if="cite(step.figure.citation)"
          class="mt-0.5 text-xs text-muted"
        >
          {{ cite(step.figure.citation) }}
        </p>
        <p
          v-if="step.figure.rule"
          class="mt-0.5 text-xs text-muted italic"
        >
          {{ t(`app.fertiliserReport.explanation.rules.${step.figure.rule}`) }}
        </p>
      </li>
    </ol>
  </div>
</template>
