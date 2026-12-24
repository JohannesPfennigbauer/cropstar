import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'
import { demoExport, openUpload, registerFarm } from './support'

async function openReport(page: Page, report: 'fieldBalance' | 'wholeFarm') {
  await page.getByRole('link', { name: 'Betrieb', exact: true }).click()
  await page.getByTestId(`open-${report}`).click()
}

test('the fertiliser report shows what is missing, lets it be fixed in the table and explains every figure', async ({ page }) => {
  await registerFarm(page)
  await (await openUpload(page, demoExport())).getByTestId('area-upload-confirm').click()
  await expect(page.getByText('Erntejahr 2026 übernommen', { exact: true })).toBeVisible()

  await openReport(page, 'fieldBalance')
  await expect(page.getByRole('heading', { name: 'Schlagbilanz', level: 1 })).toBeVisible()
  await expect(page.getByTestId('fertiliser-report-disclaimer')).toContainText('keine Verantwortung')
  await expect(page.getByTestId('fertiliser-report-sources')).toContainText('Nitrat-Aktionsprogramm-Verordnung')

  const rows = page.getByTestId('balance-row')
  await expect(rows.first()).toBeVisible()
  // Without KG number, yield or predecessor nothing is assessed, and nothing reads 0.
  await expect(rows.first().getByTestId('not-assessable').first()).toBeVisible()

  const kgMissing = page.getByTestId('fertiliser-report-missing').filter({ hasText: 'KG-Nummer des Feldstücks fehlt' })
  const before = await kgMissing.count()
  expect(before).toBeGreaterThan(0)
  // The fix opens the KG cell in place; Enter saves and the report recalculates.
  await kgMissing.first().getByTestId('fix-kg_number').click()
  const input = page.getByTestId('inline-input')
  await expect(input).toBeFocused()
  await input.fill('13029')
  await input.press('Enter')
  await expect(page.getByTestId('cell-kg').first()).toHaveText('13029')
  await expect(kgMissing).not.toHaveCount(before)

  // Topics fold to their key figure and unfold again.
  await expect(page.getByTestId('column-moisture')).toBeVisible()
  await page.getByTestId('group-harvest').click()
  await expect(page.getByTestId('column-moisture')).toHaveCount(0)
  await expect(page.getByTestId('column-yield')).toBeVisible()
  await page.getByTestId('group-harvest').click()
  await expect(page.getByTestId('column-moisture')).toBeVisible()

  // Field names help find a Plot; the crop filter narrows the table and says so.
  await expect(rows.first().getByTestId('balance-field-name')).toHaveText('Kellerberg')
  const all = await rows.count()
  await page.getByTestId('plot-crop-pill').filter({ hasText: 'Winterroggen' }).click()
  await expect(page).toHaveURL(/crop=/)
  await expect(rows).toHaveCount(1)
  await expect(page.getByTestId('fertiliser-report-filtered')).toContainText(`1 von ${all}`)
  await page.getByTestId('plot-crop-pill').filter({ hasText: 'Winterroggen' }).click()
  await expect(rows).toHaveCount(all)

  await rows.first().getByTestId('explain-row').click()
  const explanation = page.getByTestId('balance-explanation')
  await expect(explanation).toBeVisible()
  await expect(explanation.getByTestId('explanation-cap')).toContainText('Obergrenze')
  await expect(explanation.getByTestId('explanation-applied')).toContainText('Keine erledigte Düngung')
})

test('farm settings and plot details are stated in place and change the balance', async ({ page }) => {
  await registerFarm(page)
  await (await openUpload(page, demoExport())).getByTestId('area-upload-confirm').click()
  await expect(page.getByText('Erntejahr 2026 übernommen', { exact: true })).toBeVisible()

  // Irrigation is stated once per Harvest Year in the Farm view.
  await page.getByRole('link', { name: 'Betrieb', exact: true }).click()
  const settings = page.getByTestId('farm-year-settings')
  await settings.getByTestId('farm-setting-irrigates').click()
  await page.getByRole('option', { name: 'Nein', exact: true }).click()
  await settings.getByTestId('farm-setting-measures').getByText('16 Vorbeugender Grundwasserschutz').click()
  await settings.getByTestId('save-farm-settings').click()
  await expect(page.getByText('Einstellungen für 2026 gespeichert', { exact: true })).toBeVisible()

  await page.getByTestId('open-fieldBalance').click()
  await expect(page.getByTestId('fertiliser-report-settings')).toContainText('keine Beregnung')

  // Plot details are stated in the Planning page, beside the balance they change, like cells
  // of a spreadsheet.
  await page.getByRole('link', { name: 'Planung', exact: true }).click()
  await page.getByRole('tab', { name: 'Düngung' }).click()
  const grid = page.getByTestId('planning-grid')
  const picker = page.getByTestId('grid-picker')
  async function filterBy(crop: string, column: string) {
    await page.getByTestId('plot-crop-pill').filter({ hasText: crop }).click()
    await expect(grid.getByTestId(`balance-${column}`)).toHaveCount(1)
  }
  async function choose(column: string, option: string | RegExp) {
    await grid.getByTestId(`balance-${column}`).dblclick()
    await picker.getByRole('option', { name: option }).click()
    await expect(picker).toBeHidden()
  }

  // Feed or malting barley.
  await page.getByTestId('fold-details').click()
  await filterBy('Sommergerste', 'variant')
  await choose('variant', 'Sommerbraugerste')
  await expect(grid.getByTestId('balance-variant')).toHaveText('Sommerbraugerste')
  await page.getByTestId('plot-crop-pill').filter({ hasText: 'Sommergerste' }).click()

  // A predecessor credit Cropstar cannot derive is chosen from the NAPV table, and ÖPUL 16
  // needs a starting value where there is no year before.
  await filterBy('Winterroggen', 'predecessor')
  await choose('predecessor', /Ungenutzte Grünbrache mehrjährig, Leguminosenanteil 10–60 %/)
  await expect(grid.getByTestId('balance-predecessor')).toHaveText('30,0')
  await grid.getByTestId('balance-carry').click()
  await page.keyboard.type('0')
  await expect(grid.locator('revogr-edit input')).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(grid.getByTestId('balance-carry')).toHaveText('0,0')

  // A chosen yield level counts with its reason; undo takes the reason back again.
  await choose('level', 'niedrig')
  await expect(grid.getByTestId('balance-reason')).toHaveText('fehlt')
  await grid.getByTestId('balance-reason').dblclick()
  await page.keyboard.type('Trockenjahre')
  await picker.getByRole('option', { name: '„Trockenjahre“ übernehmen' }).click()
  await expect(grid.getByTestId('balance-reason')).toHaveText('Trockenjahre')
  await expect(grid.getByTestId('balance-level')).not.toHaveClass(/text-warning/)
  await page.keyboard.press('Control+z')
  await expect(grid.getByTestId('balance-reason')).toHaveText('fehlt')
  await page.keyboard.press('Control+z')
  await expect(grid.getByTestId('balance-reason')).toHaveText('')

  // The report shows what was stated, and leads back to what is missing.
  await page.getByRole('link', { name: 'Betrieb', exact: true }).click()
  await page.getByTestId('open-fieldBalance').click()
  const barley = page.getByTestId('balance-row').filter({ hasText: 'Sommergerste' })
  await expect(barley.getByTestId('cell-variant')).toContainText('Sommerbraugerste')
  const rye = page.getByTestId('balance-row').filter({ hasText: 'Winterroggen' })
  await expect(rye.getByTestId('cell-credit')).toContainText('30,0')
  await expect(rye.getByTestId('cell-carry')).toContainText('0,0')

  const missing = page.getByTestId('fertiliser-report-missing').filter({ hasText: 'Vorgänger unbekannt' })
  await missing.first().getByTestId('fix-predecessor').click()
  await expect(page).toHaveURL(/mode=fertilisation.*column=predecessor/)
  await expect(page.locator('.rgHeaderCell.focused-cell')).toHaveText('Vorfrucht')
})

test('the whole-farm records sum the farm, and the printout leaves out navigation and the incomplete list', async ({ page }) => {
  await registerFarm(page)
  await (await openUpload(page, demoExport())).getByTestId('area-upload-confirm').click()
  await expect(page.getByText('Erntejahr 2026 übernommen', { exact: true })).toBeVisible()
  await openReport(page, 'wholeFarm')

  await expect(page.getByRole('heading', { name: 'Gesamtbetriebliche Aufzeichnungen', level: 1 })).toBeVisible()
  const wholeFarm = page.getByTestId('whole-farm')
  await expect(wholeFarm.getByTestId('whole-farm-area')).toContainText('ha')
  // Without stated animal husbandry the 170 kg check cannot be assessed, and says why.
  await expect(wholeFarm.getByTestId('check-napv_manure').getByTestId('check-result')).toContainText('Tierhaltung nicht angegeben')
  const incomplete = page.getByTestId('whole-farm-incomplete')
  await expect(incomplete.getByTestId('whole-farm-missing').filter({ hasText: 'Tierhaltung nicht angegeben' })).toBeVisible()
  // Gaps of single Plots are completed in the field balance.
  await expect(incomplete.getByTestId('whole-farm-incomplete-plots')).toContainText('nicht vollständig beurteilbar')

  await page.emulateMedia({ media: 'print' })
  await expect(page.locator('header').first()).toBeHidden()
  await expect(incomplete).toBeHidden()
  await expect(page.getByTestId('print-whole-farm')).toBeHidden()
  await expect(wholeFarm).toBeVisible()
  await expect(page.getByTestId('fertiliser-report-disclaimer')).toBeVisible()
  await expect(page.getByTestId('fertiliser-report-print-lock')).toContainText('nicht gesperrt')
})
