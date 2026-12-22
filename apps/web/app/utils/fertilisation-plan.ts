/**
 * Mode 3 of the Planning page: what a Plot's balance cells show, from the recorded and the
 * Planned Balance. Pure: translation and number formatting come in.
 */
import type { Schemas } from '@cropstar/api-client'
import type { OperationRow } from './operations-plan'
import { citationText, kgN } from './fertiliser-report'

export type BalancePlan = Schemas['FertilisationRowOut']
type Row = Schemas['BalanceRowOut']
type Figure = Schemas['FigureOut']

export interface FigureCellData {
  text: string
  tip: string
  assumed?: boolean
  warn?: boolean
  /** Opens the Plot's fertilisation details. */
  details?: boolean
}

export type FertilisationRow = OperationRow & {
  figures: Record<string, FigureCellData>
  editableDetails: boolean
}

export interface Words {
  t: (key: string, values?: Record<string, unknown>) => string
  number: (value: number) => string
  locale: string
  sources: Schemas['SourceOut'][]
}

export function figureCells(plan: BalancePlan, words: Words): Record<string, FigureCellData> {
  const { t, number, locale, sources } = words
  const { recorded, planned, assumption } = plan
  const cited = (...figures: Figure[]) => [...new Set(figures.flatMap(f => f.citation ? [citationText(f.citation, sources)] : []))]
  const kg = (value: number | null) => value === null ? '–' : kgN(value, locale)
  const missing = (figure: Figure) => figure.missing.map(m => t(`app.fertiliserReport.missing.${m}`)).join('\n')
  const notAssessable = (figure: Figure) => `${t('app.fertiliserReport.notAssessable')}:\n${missing(figure)}`

  const assumed = assumptionText(plan, words)
  const yieldCell: FigureCellData = assumption
    ? {
        text: assumption.yield_t_per_ha === null ? '–' : number(assumption.yield_t_per_ha),
        tip: assumed,
        assumed: assumption.yield_basis !== 'plot'
      }
    : { text: recorded.yield_t_per_ha === null ? '–' : number(recorded.yield_t_per_ha), tip: t('app.planning.fertilisation.recordedYield') }

  function applied(row: Row): FigureCellData {
    if (row.applied.value === null) return { text: '–', tip: notAssessable(row.applied), warn: true }
    const parts = row.applied_parts.filter(part => part.effective_n !== null).map(part => t('app.planning.fertilisation.part', {
      name: part.farm_input?.name ?? t('app.operationTypes.fertilisation'),
      n: kg(part.effective_n)
    }))
    const exceeded = row.exceeded_by === null ? '' : t('app.fertiliserReport.exceeded', { n: kg(row.exceeded_by) })
    return {
      text: kg(row.applied.value),
      tip: [...parts, row.allowed.value === null ? '' : t('app.planning.fertilisation.allowed', { n: kg(row.allowed.value) }), exceeded].filter(Boolean).join('\n'),
      warn: row.exceeded_by !== null
    }
  }

  function balance(row: Row): FigureCellData {
    if (row.excluded) return { text: '–', tip: t('app.fertiliserReport.excluded') }
    const figure = row.balance_per_ha
    if (figure.value === null) return { text: '–', tip: notAssessable(figure), warn: true }
    const sum = t('app.planning.fertilisation.sum', {
      credit: kg(row.credit.value),
      carry: kg(row.carry.value),
      applied: kg(row.applied.value),
      removal: kg(row.removal.value),
      balance: kg(figure.value)
    })
    return {
      text: kg(figure.value),
      tip: [sum, assumed, ...cited(row.cap, row.removal)].filter(Boolean).join('\n'),
      assumed: assumption !== null && assumption.yield_basis !== 'plot'
    }
  }

  const difference = recorded.balance_per_ha.value !== null && planned.balance_per_ha.value !== null
    ? planned.balance_per_ha.value - recorded.balance_per_ha.value
    : null

  // The level follows from the assumed yield unless the Farm chose one.
  const assumedLevel = assumption !== null && assumption.yield_basis !== 'plot' && !planned.details.yield_level

  const gaps = planned.excluded ? [] : [...new Set(planned.missing.map(m => t(`app.fertiliserReport.missing.${m.what}`)))]

  function figure(value: Figure): FigureCellData {
    return value.value === null
      ? { text: '–', tip: planned.excluded ? '' : notAssessable(value), warn: !planned.excluded, details: true }
      : { text: kg(value.value), tip: cited(value).join('\n'), details: true }
  }

  return {
    yield: yieldCell,
    applied: applied(recorded),
    appliedPlanned: applied(planned),
    balance: balance(recorded),
    balancePlanned: balance(planned),
    difference: {
      text: difference === null ? '–' : `${difference > 0 ? '+' : ''}${kg(difference)}`,
      tip: t('app.planning.fertilisation.differenceTip')
    },
    details: {
      text: gaps.length ? t('app.planning.fertilisation.missingCount', { count: gaps.length }) : '✓',
      tip: gaps.join('\n'),
      warn: gaps.length > 0,
      details: true
    },
    level: {
      text: planned.yield_level ? t(`app.fertiliserReport.levels.${planned.yield_level}`) : '–',
      tip: assumedLevel ? assumed : cited(planned.cap).join('\n'),
      assumed: assumedLevel,
      details: true
    },
    credit: figure(planned.credit),
    cap: figure(planned.cap),
    carry: figure(planned.carry),
    kg: { text: planned.plot.kg_number === null ? '–' : String(planned.plot.kg_number), tip: '', details: true },
    ackerzahl: { text: planned.plot.ackerzahl === null ? '–' : String(planned.plot.ackerzahl), tip: '', details: true }
  }
}

/** What the harvest of a Plot without a recorded one is assumed to be, and where from. */
export function assumptionText(plan: BalancePlan, words: Words): string {
  const { t, number } = words
  const a = plan.assumption
  if (!a) return ''
  if (a.yield_t_per_ha === null) return t('app.planning.fertilisation.noYield')
  const y = number(a.yield_t_per_ha)
  const lines = [
    a.yield_basis === 'plot'
      ? t('app.planning.fertilisation.yieldPlot', { y })
      : a.yield_basis === 'farm_average' && a.average
        ? t('app.planning.fertilisation.yieldAverage', { y, from: a.average.first_year, to: a.average.last_year, count: a.average.plots })
        : a.medium_band
          ? t('app.planning.fertilisation.yieldMedium', { y, low: number(a.medium_band.low), high: number(a.medium_band.high) })
          : ''
  ]
  // Only the NAPV wheat and malting barley tables depend on protein and moisture.
  if (plan.recorded.removal_detail.basis === 'matrix' || plan.recorded.crop?.basis === 'crude_protein') {
    lines.push(t(a.quality_basis === 'farm_average' ? 'app.planning.fertilisation.qualityAverage' : 'app.planning.fertilisation.qualityStandard', {
      moisture: number(a.moisture_percent),
      protein: number(a.crude_protein_percent)
    }))
  }
  return lines.filter(Boolean).join('\n')
}
