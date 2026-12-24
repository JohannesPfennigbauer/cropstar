<script setup lang="ts">
import type { ChartOption } from './EChart.vue'
import EChart from './EChart.vue'
import type { CropBalance, CropShare, PlannedCrop, Share, TypeCount } from '~/utils/planning-charts'
import { shortCrop } from '~/utils/planning-charts'
import { weekLabel } from '~/utils/operations-plan'
import { kgN } from '~/utils/fertiliser-report'

// The three charts above the grid: area per Land Use, hectares worked per week, and one of the
// mode's own. Every value says on hover what it sums and from which Plots.
const props = defineProps<{
  year: number
  area: CropShare[]
  weeks: { weeks: string[], types: string[], values: Record<string, Share[]> }
  third:
    | { kind: 'years', years: number[], crops: (PlannedCrop | null)[], values: Share[][] }
    | { kind: 'types', types: TypeCount[] }
    | { kind: 'balance', balances: CropBalance[] }
}>()

const { t, locale } = useI18n()
const { decimal } = useFormat()
const intlLocale = computed(() => locale.value === 'en' ? 'en-GB' : 'de-AT')

const TYPE_COLORS: Record<string, string> = {
  tillage: '#9a6b4d',
  sowing: '#526749',
  mechanical_weed_control: '#d4a72c',
  mulching: '#a9c46c',
  fertilisation: '#3f8f7a',
  harvest: '#d9772f'
}
const UNPLANNED = '#d6d3cc'

/** The category's colour, lighter for each further crop of the same category. */
function cropColors(crops: (PlannedCrop | null)[]): string[] {
  const seen = new Map<string, number>()
  return crops.map((crop) => {
    if (!crop) return UNPLANNED
    const n = seen.get(crop.category) ?? 0
    seen.set(crop.category, n + 1)
    return mix(landUseColor(crop.category), [0, 0.35, -0.25, 0.55][n % 4]!)
  })
}

/** Lightens (positive) or darkens a hex colour. */
function mix(hex: string, amount: number): string {
  const target = amount > 0 ? 255 : 0
  const parts = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16))
  return `#${parts.map(c => Math.round(c + (target - c) * Math.abs(amount)).toString(16).padStart(2, '0')).join('')}`
}

const escape = (text: string) => text.replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`)
const lines = (...parts: string[]) => parts.filter(Boolean).map(escape).join('<br>')
const fromPlots = (plots: string[]) => t('app.planning.charts.fromPlots', { plots: plots.join(', ') })
const ha = (value: number) => `${decimal(Math.round(value * 100) / 100)} ha`
const cropName = (crop: PlannedCrop | null) => crop ? landUseLabel(crop.crop) : t('app.planning.charts.unplanned')

const BASE = {
  textStyle: { fontFamily: 'inherit', fontSize: 11 },
  animationDuration: 200
}
const TOOLTIP = { appendTo: 'body' as const, confine: true, padding: [3, 6], extraCssText: 'line-height: 1.35;', textStyle: { fontSize: 10 } }
const axis = { axisLabel: { fontSize: 10 }, axisTick: { show: false } }

const areaOption = computed<ChartOption>(() => ({
  ...BASE,
  color: cropColors(props.area),
  tooltip: { ...TOOLTIP, trigger: 'item' },
  legend: { type: 'scroll', orient: 'vertical', right: 0, top: 'middle', itemWidth: 8, itemHeight: 8, textStyle: { fontSize: 10 }, width: '45%' },
  series: [{
    type: 'pie',
    radius: ['45%', '80%'],
    center: ['27%', '50%'],
    label: { show: false },
    data: props.area.map(share => ({
      name: landUseLabel(share.crop),
      value: share.ha,
      tooltip: { formatter: () => lines(landUseLabel(share.crop), ha(share.ha), fromPlots(share.plots)) }
    }))
  }]
}))

const weekOption = computed<ChartOption>(() => ({
  ...BASE,
  tooltip: { ...TOOLTIP, trigger: 'item' },
  grid: { left: 32, right: 4, top: 8, bottom: 20 },
  xAxis: { type: 'category', data: props.weeks.weeks.map(w => weekLabel(w, props.year)), ...axis },
  yAxis: { type: 'value', name: 'ha', nameGap: 4, nameTextStyle: { fontSize: 10, align: 'right' }, ...axis },
  series: props.weeks.types.map(type => ({
    type: 'bar',
    stack: 'ha',
    name: t(`app.operationTypes.${type}`),
    color: TYPE_COLORS[type],
    data: props.weeks.values[type]!.map((share, index) => ({
      value: share.ha || null,
      tooltip: {
        formatter: () => lines(
          `${t(`app.operationTypes.${type}`)} · ${weekLabel(props.weeks.weeks[index]!, props.year)}`,
          ha(share.ha),
          fromPlots(share.plots)
        )
      }
    }))
  }))
}))

const thirdOption = computed<ChartOption>(() => {
  const third = props.third
  if (third.kind === 'years') {
    const colors = cropColors(third.crops)
    return {
      ...BASE,
      tooltip: { ...TOOLTIP, trigger: 'item' },
      grid: { left: 32, right: 4, top: 8, bottom: 20 },
      xAxis: { type: 'category', data: third.years.map(String), ...axis },
      yAxis: { type: 'value', name: 'ha', nameGap: 4, ...axis },
      series: third.crops.map((crop, i) => ({
        type: 'bar',
        stack: 'crops',
        name: cropName(crop),
        color: colors[i],
        data: third.values[i]!.map((share, y) => ({
          value: share.ha || null,
          tooltip: { formatter: () => lines(`${cropName(crop)} · ${third.years[y]}`, ha(share.ha), fromPlots(share.plots)) }
        }))
      }))
    }
  }
  if (third.kind === 'types') {
    return {
      ...BASE,
      tooltip: { ...TOOLTIP, trigger: 'item' },
      grid: { left: 110, right: 24, top: 4, bottom: 4 },
      xAxis: { type: 'value', show: false },
      yAxis: { type: 'category', inverse: true, data: third.types.map(c => t(`app.operationTypes.${c.type}`)), axisLabel: { fontSize: 10, width: 100, overflow: 'truncate' }, axisTick: { show: false } },
      series: [{
        type: 'bar',
        label: { show: true, position: 'right', fontSize: 10 },
        data: third.types.map(c => ({
          value: c.count,
          itemStyle: { color: TYPE_COLORS[c.type] },
          tooltip: { formatter: () => lines(t(`app.operationTypes.${c.type}`), t('app.planning.charts.operations', { count: c.count }, c.count), ha(c.ha), fromPlots(c.plots)) }
        }))
      }]
    }
  }
  const shown = third.balances
  const value = (v: number | null) => v === null ? null : Math.round(v * 10) / 10
  const tip = (b: CropBalance) => () => lines(
    landUseLabel(b.crop),
    b.recorded === null ? t('app.fertiliserReport.notAssessable') : `${t('app.planning.charts.recorded')}: ${kgN(b.recorded, intlLocale.value)} kg N/ha`,
    b.planned === null ? '' : `${t('app.planning.charts.planned')}: ${kgN(b.planned, intlLocale.value)} kg N/ha`,
    b.plots.length ? fromPlots(b.plots) : '',
    b.notAssessed.length ? t('app.planning.charts.notAssessed', { plots: b.notAssessed.join(', ') }) : '',
    t('app.planning.charts.balanceSource')
  )
  return {
    ...BASE,
    tooltip: { ...TOOLTIP, trigger: 'item' },
    legend: { top: 0, right: 0, itemWidth: 8, itemHeight: 8, textStyle: { fontSize: 10 } },
    grid: { left: 32, right: 4, top: 22, bottom: shown.length > 5 ? 36 : 20 },
    xAxis: { type: 'category', data: shown.map(b => shortCrop(landUseLabel(b.crop))), axisLabel: { fontSize: 10, interval: 0, rotate: shown.length > 5 ? 35 : 0 }, axisTick: { show: false } },
    yAxis: { type: 'value', name: 'kg N/ha', nameGap: 4, ...axis },
    series: (['recorded', 'planned'] as const).map(key => ({
      type: 'bar',
      name: t(`app.planning.charts.${key}`),
      color: key === 'recorded' ? '#526749' : '#a9c46c',
      data: shown.map(b => ({ value: value(b[key]), tooltip: { formatter: tip(b) } }))
    }))
  }
})

const charts = computed(() => [
  { key: 'area', title: t('app.planning.charts.area', { year: props.year }), option: areaOption.value, empty: props.area.length === 0 },
  { key: 'weeks', title: t('app.planning.charts.weeks'), option: weekOption.value, empty: props.weeks.weeks.length === 0 },
  {
    key: 'third',
    title: t(`app.planning.charts.third.${props.third.kind}`),
    option: thirdOption.value,
    empty: props.third.kind === 'years'
      ? props.third.crops.length === 0
      : props.third.kind === 'types'
        ? props.third.types.length === 0
        : props.third.balances.every(b => b.recorded === null)
  }
])
</script>

<template>
  <figure
    v-for="chart in charts"
    :key="chart.key"
    class="min-w-0"
    :data-testid="`chart-${chart.key}`"
  >
    <figcaption class="text-xs font-medium text-toned">
      {{ chart.title }}
    </figcaption>
    <div
      v-if="chart.empty"
      class="flex h-52 items-center justify-center text-xs text-muted"
    >
      {{ t(`app.planning.charts.empty.${chart.key === 'third' ? props.third.kind : chart.key}`) }}
    </div>
    <EChart
      v-else
      class="h-52"
      :option="chart.option"
    />
  </figure>
</template>
