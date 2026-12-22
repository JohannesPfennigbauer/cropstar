import { landUseLabel } from './land-use'

/** One cell of the Crop Plan: a Land Use and, optionally, the seed for it. */
export interface PlanCell {
  landUseCode: string
  seedId: string | null
}

export interface LandUseOption { code: string, name: string, category?: import('./land-use').LandUseCategory }
export interface SeedOption { id: string, name: string, variety: string | null, land_use_code: string | null }

/** What a seed is called in a cell: its variety, else its name. */
export function seedLabel(seed: SeedOption): string {
  return seed.variety || seed.name
}

/** The cell as text, the way it is copied: "Winterdinkel (Spelz) · Ebners Rotkorn". */
export function planCellText(cell: PlanCell | null, landUses: Map<string, LandUseOption>, seeds: Map<string, SeedOption>): string | null {
  if (!cell) return null
  const landUse = landUses.get(cell.landUseCode)
  const name = landUse ? landUseLabel(landUse.name) : cell.landUseCode
  const seed = cell.seedId ? seeds.get(cell.seedId) : undefined
  return seed ? `${name} · ${seedLabel(seed)}` : name
}

const normal = (text: string) => text.trim().toLocaleLowerCase('de')

/**
 * Reads pasted or typed text back into a cell: the Land Use by its name or AMA code, then
 * optionally the seed by variety or name among the seed for that Land Use. Empty text clears
 * the cell; text that names nothing known is `'unknown'`.
 */
export function parsePlanCell(text: string | null, landUses: LandUseOption[], seeds: SeedOption[]): PlanCell | null | 'unknown' {
  if (text === null || text.trim() === '') return null
  const [landUsePart = '', seedPart] = text.split(/\s+·\s+|\t/, 2)
  const wanted = normal(landUsePart)
  const landUse = landUses.find(l => normal(landUseLabel(l.name)) === wanted)
    ?? landUses.find(l => normal(l.name) === wanted || normal(l.code) === wanted)
  if (!landUse) return 'unknown'
  if (seedPart === undefined || seedPart.trim() === '') return { landUseCode: landUse.code, seedId: null }
  const seedWanted = normal(seedPart)
  const seed = seeds
    .filter(s => s.land_use_code === null || s.land_use_code === landUse.code)
    .find(s => normal(seedLabel(s)) === seedWanted || normal(s.name) === seedWanted)
  return seed ? { landUseCode: landUse.code, seedId: seed.id } : 'unknown'
}

/** A Planning row in the Crop Plan mode: what its cells need beyond the Plot. */
export interface CropPlanRow {
  id: string
  /** Column key → why that cell is a Suggestion; cells not listed are confirmed or empty. */
  suggested: Record<string, string>
  /** Column key → the Rotation Breaks and Rotation Notes that apply, one per line. */
  notes: Record<string, string>
  /** Shown when the Plot follows the Farm's default rotation, e.g. "Standard: Hauptfolge". */
  defaultRotation: string | null
}
