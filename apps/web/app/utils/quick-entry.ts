export interface TypeOption { value: string, label: string }

/**
 * Operation Types whose name the typed text could be the start of: the name itself or one of its
 * words ("dün" → Düngung, "unkraut" → Mechanische Unkrautregulierung). Names starting with it come first.
 */
export function suggestTypes(text: string, types: TypeOption[]): TypeOption[] {
  const typed = text.trim().toLocaleLowerCase()
  if (typed.length < 2) return []
  const words = (label: string) => label.toLocaleLowerCase().split(/[\s-]+/)
  return types
    .filter(type => type.label.toLocaleLowerCase().startsWith(typed) || words(type.label).some(word => word.startsWith(typed)))
    .sort((a, b) => Number(b.label.toLocaleLowerCase().startsWith(typed)) - Number(a.label.toLocaleLowerCase().startsWith(typed)))
}
