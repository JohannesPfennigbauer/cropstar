import type { Schemas } from '@cropstar/api-client'

export interface Pill<V extends string = string> {
  value: V
  label: string
  icon?: string
  /** Classes of a coloured dot in front of the label, e.g. for priorities. */
  dot?: string
}

export const PRIORITIES = ['none', 'low', 'normal', 'high'] as const satisfies readonly Schemas['Priority'][]

/** A filled dot per priority; no priority is an empty ring. */
export const PRIORITY_DOT: Record<Schemas['Priority'], string> = {
  none: 'border-[1.5px] border-accented',
  low: 'bg-yellow-200 ring-1 ring-yellow-400/60',
  normal: 'bg-amber-400',
  high: 'bg-red-600'
}
