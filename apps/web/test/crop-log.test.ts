import { describe, expect, it } from 'vitest'
import { activityLabel, logAmount } from '../app/utils/crop-log'

const names: Record<string, string> = {
  'app.operationTypes.tillage': 'Bodenbearbeitung',
  'app.operationTypes.fertilisation': 'Düngung',
  'app.operationTypes.harvest': 'Ernte',
  'app.operationTypes.sowing': 'Aussaat',
  'app.details.values.tillageImplement.disc_harrow': 'Scheibenegge',
  'app.details.values.harvestedProduct.grain': 'Korn',
  'app.details.values.sowingPurpose.main_crop': 'Hauptkultur'
}
const t = (key: string) => names[key] ?? key

describe('activityLabel', () => {
  it('names the Operation Type and its telling detail', () => {
    expect(activityLabel(t, 'tillage', 'disc_harrow')).toBe('Bodenbearbeitung · Scheibenegge')
    expect(activityLabel(t, 'sowing', 'main_crop')).toBe('Aussaat · Hauptkultur')
    expect(activityLabel(t, 'harvest', 'grain')).toBe('Ernte · Korn')
  })

  it('is the type alone without a detail, and fertilisation never has one', () => {
    expect(activityLabel(t, 'tillage', null)).toBe('Bodenbearbeitung')
    expect(activityLabel(t, 'fertilisation', 'anything')).toBe('Düngung')
  })
})

describe('logAmount', () => {
  it('rounds import noise per unit', () => {
    expect(logAmount(3.4599083124297203, 't_per_ha', 'de-AT')).toBe('3,46')
    expect(logAmount(13.959764855516434, 'm3_per_ha', 'de-AT')).toBe('14')
    expect(logAmount(170, 'kg_per_ha', 'de-AT')).toBe('170')
    expect(logAmount(19840.4, 'seeds_per_ha', 'en-GB')).toBe('19,840')
  })
})
