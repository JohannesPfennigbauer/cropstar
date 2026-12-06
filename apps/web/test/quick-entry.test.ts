import { describe, expect, it } from 'vitest'
import { suggestTypes } from '../app/utils/quick-entry'

const types = [
  { value: 'tillage', label: 'Bodenbearbeitung' },
  { value: 'mechanical_weed_control', label: 'Mechanische Unkrautregulierung' },
  { value: 'fertilisation', label: 'Düngung' },
  { value: 'mulching', label: 'Mulchen' }
]

describe('suggestTypes', () => {
  it('matches the start of the name or of one of its words, names first', () => {
    expect(suggestTypes('dün', types).map(t => t.value)).toEqual(['fertilisation'])
    expect(suggestTypes('Unkraut', types).map(t => t.value)).toEqual(['mechanical_weed_control'])
    expect(suggestTypes('m', types)).toEqual([])
    expect(suggestTypes('mu', types).map(t => t.value)).toEqual(['mulching'])
  })

  it('suggests nothing for free text', () => {
    expect(suggestTypes('Zaun reparieren', types)).toEqual([])
  })
})
