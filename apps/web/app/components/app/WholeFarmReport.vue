<script setup lang="ts">
import type { Schemas } from '@cropstar/api-client'
import { plotNumbers } from '~/utils/crop-log'
import { citationText, kgN } from '~/utils/fertiliser-report'

// The whole-farm records of NAPV § 8 Abs. 1, in the order of its numbers.
const props = defineProps<{
  report: Schemas['WholeFarmOut']
  sources: Schemas['SourceOut'][]
}>()

const { t, locale } = useI18n()
const { decimal } = useFormat()

type Line = Schemas['CategoryLineOut']
type Origin = Schemas['OriginAmountOut']['origin']

const ORIGINS: Origin[] = ['own', 'contract', 'purchased', null]

const kg = (value: number) => kgN(value, locale.value)
const amount = (value: Schemas['AmountOut']) =>
  value.kg === null
    ? t('app.fertiliserReport.wholeFarm.notAssessable', { reasons: value.missing.map(what => t(`app.fertiliserReport.missing.${what}`)).join(', ') })
    : kg(value.kg)
const optional = (value: number | null) => value === null ? '–' : kg(value)
const factor = (value: number | null) => value === null ? '–' : decimal(value)

const manureLines = computed(() => props.report.lines.filter(line => line.manure))
const shownOrigins = computed(() => ORIGINS.filter(origin =>
  manureLines.value.some(line => line.by_origin.some(o => o.origin === origin))))

function byOrigin(line: Line, origin: Origin): number {
  return line.by_origin.find(o => o.origin === origin)?.kg ?? 0
}
function originLabel(origin: Origin): string {
  return t(`app.fertiliserReport.wholeFarm.origins.${origin ?? 'unstated'}`)
}
function category(line: Line): string {
  return t(`app.farmInputs.categories.${line.category}`)
}
function level(crop: Schemas['CropCapOut']): string {
  return crop.yield_level ? t(`app.fertiliserReport.levels.${crop.yield_level}`) : '–'
}
const demand = computed(() => props.report.demand)
const demandReasons = computed(() => demand.value.missing.map(what => t(`app.fertiliserReport.missing.${what}`)).join(', '))
</script>

<template>
  <section
    class="mt-8 space-y-6 text-sm print:break-before-page"
    data-testid="whole-farm"
  >
    <div>
      <h3 class="text-lg font-semibold text-highlighted">
        {{ t('app.fertiliserReport.wholeFarm.title') }}
      </h3>
      <p class="text-xs text-muted">
        {{ t('app.fertiliserReport.wholeFarm.lead') }}
      </p>
    </div>

    <div>
      <h4 class="font-semibold">
        {{ t('app.fertiliserReport.wholeFarm.area') }}
      </h4>
      <dl class="mt-1 grid grid-cols-[auto_auto] justify-start gap-x-6 gap-y-0.5 tabular-nums">
        <dt class="text-muted">
          {{ t('app.fertiliserReport.wholeFarm.agriculturalArea') }}
        </dt>
        <dd data-testid="whole-farm-area">
          {{ decimal(report.area_ha) }} ha
        </dd>
        <dt class="text-muted">
          {{ t('app.fertiliserReport.wholeFarm.fertilisedArea') }}
        </dt>
        <dd>{{ decimal(report.fertilised_area_ha) }} ha</dd>
      </dl>
    </div>

    <div>
      <h4 class="font-semibold">
        {{ t('app.fertiliserReport.wholeFarm.manure') }}
      </h4>
      <div class="overflow-x-auto print:overflow-visible">
        <table
          v-if="manureLines.length"
          class="mt-1 w-full max-w-4xl text-left tabular-nums print:max-w-none print:text-xs"
          data-testid="whole-farm-manure"
        >
          <thead class="text-xs text-muted">
            <tr>
              <th class="py-1 pr-3 font-medium">
                {{ t('app.fertiliserReport.wholeFarm.category') }}
              </th>
              <th
                v-for="origin in shownOrigins"
                :key="origin ?? 'unstated'"
                class="py-1 pr-3 text-right font-medium"
              >
                {{ originLabel(origin) }}
              </th>
              <th class="py-1 text-right font-medium">
                {{ t('app.fertiliserReport.wholeFarm.abLager') }}
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-default">
            <tr
              v-for="line in manureLines"
              :key="line.category"
            >
              <td class="py-1 pr-3">
                {{ category(line) }}
              </td>
              <td
                v-for="origin in shownOrigins"
                :key="origin ?? 'unstated'"
                class="py-1 pr-3 text-right"
                :class="{ 'text-warning': origin === null }"
              >
                {{ kg(byOrigin(line, origin)) }}
              </td>
              <td class="py-1 text-right font-medium">
                {{ kg(line.ab_lager) }}
              </td>
            </tr>
          </tbody>
        </table>
        <p
          v-else-if="report.manure.kg === 0"
          class="mt-1 text-muted"
        >
          {{ t('app.fertiliserReport.wholeFarm.noManure') }}
        </p>
      </div>
      <dl class="mt-2 grid grid-cols-[auto_auto] justify-start gap-x-6 gap-y-0.5 tabular-nums">
        <dt class="text-muted">
          {{ t('app.fertiliserReport.wholeFarm.animalN') }}
        </dt>
        <dd>{{ amount(report.animal_n) }}</dd>
        <dt class="text-muted">
          {{ t('app.fertiliserReport.wholeFarm.takenOver') }}
        </dt>
        <dd>{{ amount(report.taken_over) }}</dd>
        <dt class="text-muted">
          {{ t('app.fertiliserReport.wholeFarm.manureApplied') }}
        </dt>
        <dd
          class="font-medium"
          data-testid="whole-farm-manure-total"
        >
          {{ amount(report.manure) }}
        </dd>
      </dl>
      <AppWholeFarmCheck
        :check="report.napv_manure"
        :title="t('app.fertiliserReport.wholeFarm.checks.napv_manure')"
        :area-ha="report.area_ha"
        :sources="sources"
      />
      <AppWholeFarmCheck
        v-if="report.organic_manure"
        :check="report.organic_manure"
        :title="t('app.fertiliserReport.wholeFarm.checks.organic_manure')"
        :area-ha="report.area_ha"
        :sources="sources"
      />
    </div>

    <div>
      <h4 class="font-semibold">
        {{ t('app.fertiliserReport.wholeFarm.applied') }}
      </h4>
      <div class="overflow-x-auto print:overflow-visible">
        <table
          v-if="report.lines.length"
          class="mt-1 w-full max-w-4xl text-left tabular-nums print:max-w-none print:text-xs"
          data-testid="whole-farm-applied"
        >
          <thead class="text-xs text-muted">
            <tr>
              <th class="py-1 pr-3 font-medium">
                {{ t('app.fertiliserReport.wholeFarm.category') }}
              </th>
              <th class="py-1 pr-3 text-right font-medium">
                {{ t('app.fertiliserReport.wholeFarm.abLager') }}
              </th>
              <th class="py-1 pr-3 text-right font-medium">
                {{ t('app.fertiliserReport.wholeFarm.loss') }}
              </th>
              <th class="py-1 pr-3 text-right font-medium">
                {{ t('app.fertiliserReport.wholeFarm.fieldApplied') }}
              </th>
              <th class="py-1 pr-3 text-right font-medium">
                {{ t('app.fertiliserReport.wholeFarm.availability') }}
              </th>
              <th class="py-1 text-right font-medium">
                {{ t('app.fertiliserReport.wholeFarm.effective') }}
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-default">
            <tr
              v-for="line in report.lines"
              :key="line.category"
            >
              <td class="py-1 pr-3">
                {{ category(line) }}
              </td>
              <td class="py-1 pr-3 text-right">
                {{ kg(line.ab_lager) }}
              </td>
              <td class="py-1 pr-3 text-right">
                {{ line.application_loss === null ? '–' : `${decimal(line.application_loss * 100)} %` }}
              </td>
              <td class="py-1 pr-3 text-right">
                {{ kg(line.field_applied) }}
              </td>
              <td class="py-1 pr-3 text-right">
                {{ line.annual_availability === null ? t('app.fertiliserReport.wholeFarm.fromInput') : factor(line.annual_availability) }}
              </td>
              <td class="py-1 text-right">
                {{ kg(line.effective) }}
              </td>
            </tr>
          </tbody>
          <tfoot class="border-t border-default font-medium">
            <tr>
              <td class="py-1 pr-3">
                {{ t('app.fertiliserReport.wholeFarm.total') }}
              </td>
              <td />
              <td />
              <td
                class="py-1 pr-3 text-right"
                data-testid="whole-farm-field-applied"
              >
                {{ amount(report.field_applied) }}
              </td>
              <td />
              <td
                class="py-1 text-right"
                data-testid="whole-farm-effective"
              >
                {{ amount(report.effective) }}
              </td>
            </tr>
          </tfoot>
        </table>
        <p
          v-else
          class="mt-1 text-muted"
        >
          {{ report.effective.kg === 0 ? t('app.fertiliserReport.wholeFarm.noFertiliser') : amount(report.effective) }}
        </p>
      </div>
      <p
        v-if="report.lines[0]?.citation"
        class="mt-1 text-xs text-muted"
      >
        {{ citationText(report.lines[0].citation, sources) }}
      </p>
      <AppWholeFarmCheck
        :check="report.wrg"
        :title="t(`app.fertiliserReport.wholeFarm.checks.${report.wrg.limit}`)"
        :area-ha="report.area_ha"
        :sources="sources"
      />
    </div>

    <UAlert
      v-if="report.mineral_on_organic.length"
      color="error"
      variant="subtle"
      icon="i-lucide-flask-conical"
      :title="t('app.fertiliserReport.wholeFarm.mineralTitle')"
      data-testid="whole-farm-mineral"
    >
      <template #description>
        <ul class="space-y-0.5">
          <li
            v-for="use in report.mineral_on_organic"
            :key="use.operation_id"
          >
            <span class="tabular-nums">{{ plotNumbers([{ field_number: use.field_number, number: use.plot_number }]) }}</span>
            {{ use.land_use_name }} · {{ use.farm_input?.name ?? '–' }} · {{ kg(use.kg) }} kg N
          </li>
        </ul>
        <p
          v-if="report.mineral_citation"
          class="mt-1 text-xs"
        >
          {{ citationText(report.mineral_citation, sources) }}
        </p>
      </template>
    </UAlert>

    <div>
      <h4 class="font-semibold">
        {{ t('app.fertiliserReport.wholeFarm.crops') }}
      </h4>
      <div class="overflow-x-auto print:overflow-visible">
        <table
          class="mt-1 w-full max-w-4xl text-left tabular-nums print:max-w-none print:text-xs"
          data-testid="whole-farm-crops"
        >
          <thead class="text-xs text-muted">
            <tr>
              <th class="py-1 pr-3 font-medium">
                {{ t('app.fertiliserReport.columns.crop') }}
              </th>
              <th class="py-1 pr-3 text-right font-medium">
                {{ t('app.fertiliserReport.wholeFarm.cropArea') }}
              </th>
              <th class="py-1 pr-3 font-medium">
                {{ t('app.fertiliserReport.columns.level') }}
              </th>
              <th class="py-1 pr-3 text-right font-medium">
                {{ t('app.fertiliserReport.columns.cap') }}
              </th>
              <th class="py-1 pr-3 text-right font-medium">
                {{ t('app.fertiliserReport.columns.carry') }}
              </th>
              <th class="py-1 pr-3 text-right font-medium">
                {{ t('app.fertiliserReport.columns.credit') }}
              </th>
              <th class="py-1 text-right font-medium">
                {{ t('app.fertiliserReport.wholeFarm.allowedKg') }}
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-default">
            <tr
              v-for="crop in report.crops"
              :key="`${crop.crop_key ?? crop.label}-${crop.yield_level}-${crop.cap}`"
            >
              <td class="py-1 pr-3">
                {{ crop.label }}
                <span
                  v-if="crop.plots > 1"
                  class="text-xs text-muted"
                >({{ t('app.fertiliserReport.wholeFarm.plots', { count: crop.plots }) }})</span>
              </td>
              <td class="py-1 pr-3 text-right">
                {{ decimal(crop.area_ha) }}
              </td>
              <td class="py-1 pr-3">
                {{ level(crop) }}
              </td>
              <td class="py-1 pr-3 text-right">
                {{ optional(crop.cap) }}
              </td>
              <td class="py-1 pr-3 text-right">
                {{ optional(crop.carry) }}
              </td>
              <td class="py-1 pr-3 text-right">
                {{ optional(crop.credit) }}
              </td>
              <td
                class="py-1 text-right"
                :class="{ 'text-warning': crop.allowed_kg === null }"
              >
                {{ crop.allowed_kg === null ? t('app.fertiliserReport.notAssessable') : kg(crop.allowed_kg) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <dl
        class="mt-3 grid grid-cols-[auto_auto] justify-start gap-x-6 gap-y-0.5 tabular-nums"
        data-testid="whole-farm-demand"
      >
        <dt class="text-muted">
          {{ t('app.fertiliserReport.wholeFarm.caps') }}
        </dt>
        <dd>{{ optional(demand.caps_kg) }}</dd>
        <dt class="text-muted">
          − {{ t('app.fertiliserReport.wholeFarm.carry') }}
        </dt>
        <dd>{{ optional(demand.carry_kg) }}</dd>
        <dt class="text-muted">
          − {{ t('app.fertiliserReport.wholeFarm.credit') }}
        </dt>
        <dd>{{ optional(demand.credit_kg) }}</dd>
        <dt class="font-medium">
          = {{ t('app.fertiliserReport.wholeFarm.demand') }}
        </dt>
        <dd class="font-medium">
          {{ optional(demand.demand_kg) }}
        </dd>
        <dt class="text-muted">
          {{ t('app.fertiliserReport.wholeFarm.effective') }}
        </dt>
        <dd>{{ optional(demand.effective_kg) }}</dd>
        <dt class="font-medium">
          {{ t('app.fertiliserReport.wholeFarm.farmBalance') }}
        </dt>
        <dd
          class="font-medium"
          :class="{
            'text-success': demand.result === 'met',
            'text-error': demand.result === 'exceeded',
            'text-warning': demand.result === 'not_assessable'
          }"
          data-testid="whole-farm-balance"
        >
          <template v-if="demand.result === 'not_assessable'">
            {{ t('app.fertiliserReport.wholeFarm.notAssessable', { reasons: demandReasons }) }}
          </template>
          <template v-else>
            {{ optional(demand.balance_kg) }} ·
            {{ demand.result === 'met' ? t('app.fertiliserReport.wholeFarm.withinDemand') : t('app.fertiliserReport.wholeFarm.aboveDemand') }}
          </template>
        </dd>
      </dl>
      <p class="mt-1 text-xs text-muted">
        {{ t('app.fertiliserReport.wholeFarm.demandNote') }}
      </p>
    </div>
  </section>
</template>
