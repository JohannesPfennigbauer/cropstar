/**
 * How sources are named: tooltips use the short name and the place within the source; the page
 * ends with the full citations of those it uses.
 */
export interface SourceRef {
  short: string
  citation: string
  url: string
  ref?: string
  /** A value the Farm entered itself. */
  own?: boolean
}

export const shortSource = (source: SourceRef) => [source.short, source.ref].filter(Boolean).join(', ')

/** Each cited work once, by its short name; the Farm's own values are no source. */
export function citedSources(sources: SourceRef[]): SourceRef[] {
  const found = new Map(sources.filter(s => !s.own).map(s => [s.citation, s]))
  return [...found.values()].sort((a, b) => a.short.localeCompare(b.short, 'de-AT') || a.citation.localeCompare(b.citation, 'de-AT'))
}
