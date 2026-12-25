import { expect, type Page, test } from '@playwright/test'
import { seedDemoAdmin, signIn } from './support'

/** The Planning page with every Plot, not only the active ones it starts with. */
async function openPlanning(page: Page) {
  await page.getByRole('link', { name: 'Planung', exact: true }).click()
  // The dashboard has the same pills and stays up while this page loads.
  await expect(page.getByTestId('planning-charts')).toBeVisible()
  await page.getByTestId('plot-group-pill').filter({ hasText: 'Aktive' }).click()
}

test('the menu offers Übersicht, Aufgaben, Planung and Betrieb, and every report opens as a print preview from the Farm', async ({ page }) => {
  const { email, password } = seedDemoAdmin('e2e-reports')
  await signIn(page, email, password)

  await expect(page.getByRole('navigation').getByRole('link')).toHaveText(['Übersicht', 'Aufgaben', 'Planung', 'Betrieb'])

  for (const [key, title] of [['cropLog', 'Pflanzenbaujournal'], ['fieldBalance', 'Schlagbilanz'], ['wholeFarm', 'Gesamtbetriebliche Aufzeichnungen']]) {
    await page.getByRole('link', { name: 'Betrieb', exact: true }).click()
    await page.getByTestId('reports').getByTestId(`open-${key}`).click()
    await expect(page.getByRole('heading', { name: title, level: 1 })).toBeVisible()
    await expect(page.getByTestId('report-year')).toBeVisible()
    await expect(page.getByRole('button', { name: 'Drucken / als PDF speichern' })).toBeVisible()
    // The report itself carries the Farm and Harvest Year it is for.
    await expect(page.getByRole('heading', { name: title, level: 2 })).toBeVisible()
  }

  await page.getByTestId('report-back').click()
  await expect(page.getByTestId('reports')).toBeVisible()
})

test('planning shows the Plots with the base columns, keeps mode and filter in the address and is desktop only', async ({ page }) => {
  const { email, password } = seedDemoAdmin('e2e-planning')
  await signIn(page, email, password)

  await page.getByRole('link', { name: 'Planung', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Planung', level: 1 })).toBeVisible()
  const grid = page.getByTestId('planning-grid')
  await expect(grid.getByRole('columnheader', { name: 'FS.Schlag' })).toBeVisible()
  await expect(grid.getByRole('columnheader', { name: 'Kultur' })).toBeVisible()
  await expect(grid.getByRole('gridcell', { name: 'Winterroggen' })).toBeVisible()
  // Fallow ground is left out until asked for.
  await expect(page.getByTestId('plot-group-pill').filter({ hasText: 'Aktive' })).toHaveAttribute('aria-pressed', 'true')
  await expect(grid.getByRole('gridcell', { name: 'Grünbrache' })).toHaveCount(0)
  for (const chart of ['area', 'weeks', 'third']) await expect(page.getByTestId(`chart-${chart}`)).toBeVisible()

  await page.getByTestId('plot-crop-pill').filter({ hasText: 'Winterroggen' }).click()
  await page.getByRole('tab', { name: 'Maßnahmen' }).click()
  await expect(page).toHaveURL(/mode=operations/)
  await expect(page).toHaveURL(/crop=/)
  await expect(grid.getByRole('gridcell', { name: 'Winterroggen' })).toBeVisible()
  await expect(grid.getByRole('gridcell', { name: 'Sommergerste' })).toHaveCount(0)

  await page.setViewportSize({ width: 390, height: 844 })
  await expect(page.getByTestId('planning-desktop-only')).toBeVisible()
  await expect(grid).toBeHidden()
  await page.getByTestId('user-menu').click()
  await expect(page.getByRole('menuitem', { name: 'Betrieb', exact: true })).toBeVisible()
  await expect(page.getByRole('menuitem', { name: 'Planung', exact: true })).toHaveCount(0)
})

test('the crop plan is picked in a cell, pasted over several Plots, undone and kept', async ({ page }) => {
  const { email, password } = seedDemoAdmin('e2e-crop-plan')
  await signIn(page, email, password)
  await openPlanning(page)

  const cell = (row: number, column: number) =>
    page.locator(`revogr-data[col-type=rgCol] .rgCell[data-rgrow="${row}"][data-rgcol="${column}"]`)
  // Column 0 is the Plot's rotation; the plan years follow.
  const firstYear = async () => Promise.all([0, 1, 2, 3].map(row => cell(row, 1).innerText()))

  // Typing on a cell opens the picker with that letter; Enter takes the first match.
  await cell(0, 1).click()
  await page.keyboard.type('winterdinkel')
  const picker = page.getByTestId('grid-picker')
  await expect(page.getByPlaceholder('Kultur suchen …')).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(picker).toBeHidden()
  await expect(cell(0, 1)).toHaveText('Winterdinkel (spelz)')

  await cell(0, 1).click()
  await page.keyboard.press('Control+c')
  await cell(1, 1).click()
  await cell(3, 1).click({ modifiers: ['Shift'] })
  await page.keyboard.press('Control+v')
  await expect.poll(firstYear).toEqual(Array(4).fill('Winterdinkel (spelz)'))

  await page.keyboard.press('Control+z')
  await expect.poll(firstYear).toEqual(['Winterdinkel (spelz)', '', '', ''])

  await page.reload()
  await expect(cell(0, 1)).toHaveText('Winterdinkel (spelz)')
  await expect(cell(1, 1)).toHaveText('')
})

test('a standard rotation suggests the next years, which are taken with one click and undone', async ({ page }) => {
  const { email, password } = seedDemoAdmin('e2e-rotation')
  await signIn(page, email, password)

  await page.getByRole('link', { name: 'Betrieb', exact: true }).click()
  const rotations = page.getByTestId('standard-rotations')
  await rotations.getByTestId('add-rotation').click()
  await rotations.getByTestId('rotation-name').fill('Hauptfolge')
  for (const crop of ['Winterroggen', 'Sommergerste', 'Sonnenblumen']) {
    await rotations.getByTestId('rotation-add-step').click()
    await page.getByPlaceholder('Kultur suchen …').fill(crop)
    await page.getByRole('option', { name: new RegExp(`^${crop}`) }).first().click()
  }
  await rotations.getByTestId('save-rotation').click()
  await expect(rotations.getByTestId('standard-rotation')).toContainText('Winterroggen → Sommergerste → Sonnenblumen')
  await expect(rotations.getByTestId('rotation-default')).toBeVisible()

  await openPlanning(page)
  const cell = (row: number, column: number) =>
    page.locator(`revogr-data[col-type=rgCol] .rgCell[data-rgrow="${row}"][data-rgcol="${column}"]`)
  // Plot 1.1 grows winter rye: the rotation continues with spring barley, sunflowers, rye.
  await expect(cell(0, 0)).toHaveText('Hauptfolge (Standard)')
  await expect(cell(0, 1).getByTestId('crop-plan-suggestion')).toHaveText('Sommergerste')
  await expect(cell(0, 2).getByTestId('crop-plan-suggestion')).toHaveText('Sonnenblumen')
  await cell(0, 1).getByTestId('crop-plan-suggestion').hover()
  await expect(page.getByTestId('planning-grid-tip')).toContainText('Standardfruchtfolge „Hauptfolge“')

  // The selected cells alone, then all of them.
  await cell(0, 1).click()
  await page.getByTestId('confirm-selected').click()
  await expect(cell(0, 1).getByTestId('crop-plan-suggestion')).toHaveCount(0)
  await expect(cell(0, 2).getByTestId('crop-plan-suggestion')).toHaveText('Sonnenblumen')
  await page.keyboard.press('Control+z')
  await expect(cell(0, 1).getByTestId('crop-plan-suggestion')).toHaveText('Sommergerste')

  await page.getByTestId('confirm-all').click()
  await expect(page.getByTestId('crop-plan-suggestions')).toBeHidden()
  await expect(cell(0, 1)).toHaveText('Sommergerste')
  await expect(cell(0, 1).getByTestId('crop-plan-suggestion')).toHaveCount(0)

  await cell(0, 1).click()
  await page.keyboard.press('Control+z')
  await expect(cell(0, 1).getByTestId('crop-plan-suggestion')).toHaveText('Sommergerste')
  await expect(page.getByTestId('crop-plan-suggestions')).toBeVisible()
})

test('a crop planned back within its rotation break carries a neutral note with its source', async ({ page }) => {
  const { email, password } = seedDemoAdmin('e2e-rotation-notes')
  await signIn(page, email, password)
  // Sunflowers, then rye, then sunflowers again: plot 2.1 grows sunflowers in 2026.
  const status = await page.evaluate(async () => {
    const farm = (await (await fetch('/api/me')).json()).memberships[0].farm.id
    const response = await fetch(`/api/farms/${farm}/standard-rotations`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ name: 'Kurz', land_use_codes: ['307', '142'] })
    })
    return response.status
  })
  expect(status).toBe(201)

  await openPlanning(page)
  const cell = (row: number, column: number) =>
    page.locator(`revogr-data[col-type=rgCol] .rgCell[data-rgrow="${row}"][data-rgcol="${column}"]`)
  await expect(cell(2, 2).getByTestId('crop-plan-suggestion')).toHaveText('Sonnenblumen')
  await expect(cell(2, 2).getByTestId('crop-plan-note')).toBeVisible()
  await expect(cell(2, 1).getByTestId('crop-plan-note')).toHaveCount(0)

  await cell(2, 2).getByTestId('crop-plan-suggestion').hover()
  const tip = page.getByTestId('planning-grid-tip')
  await expect(tip).toContainText('Anbaupause Sonnenblume: 6 Jahre (zuletzt 2026)')
  await expect(tip).toContainText('LfULG 2025')
  await expect(page.getByTestId('source-list')).toContainText('LfULG Sachsen')
})

test('the next Harvest Year starts from the crop plan, with unplanned Plots standing out', async ({ page }) => {
  const { email, password } = seedDemoAdmin('e2e-next-year')
  await signIn(page, email, password)
  await openPlanning(page)

  const cell = (row: number, column: number) =>
    page.locator(`revogr-data[col-type=rgCol] .rgCell[data-rgrow="${row}"][data-rgcol="${column}"]`)
  await cell(0, 1).click()
  await page.keyboard.type('sommerhafer')
  await expect(page.getByPlaceholder('Kultur suchen …')).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(cell(0, 1)).toHaveText('Sommerhafer')

  await page.getByTestId('create-next-year').click()
  await page.getByTestId('confirm-next-year').click()
  await expect(page.getByText('Erntejahr 2027 angelegt: 4 Schläge').first()).toBeVisible()
  await expect(page.getByTestId('harvest-year')).toContainText('2027')

  const crops = page.locator('revogr-data[col-type=colPinStart] .rgCell[data-rgcol="1"]')
  await expect(crops.first()).toHaveText('Sommerhafer')
  await expect(page.getByTestId('crop-unplanned')).toHaveCount(3)
  await expect(page.getByTestId('create-next-year')).toContainText('2028')
})

test('a rotation is built year by year from crop cards, and own crop values show in it', async ({ page }) => {
  const { email, password } = seedDemoAdmin('e2e-cards')
  await signIn(page, email, password)

  // An own margin replaces the source for the crop, and its variety would follow it.
  await page.getByRole('link', { name: 'Betrieb', exact: true }).click()
  await page.getByRole('link', { name: 'Betriebsmittel öffnen' }).click()
  const sunflower = page.locator('[data-testid="crop-value-row"][data-crop="sunflower"]')
  const margin = sunflower.getByTestId('crop-gross_margin_eur_ha')
  await expect(margin).toContainText('568,05')
  await margin.getByTestId('inline-value').click()
  await margin.getByTestId('inline-input').fill('600')
  await margin.getByTestId('inline-input').press('Enter')
  await expect(margin).toContainText('600')

  // A variety is added from its crop's row, with the crop's Land Use filled in.
  await sunflower.getByTestId('add-variety').click()
  const editor = page.getByRole('dialog')
  await expect(editor.getByTestId('input-land-use')).toContainText('Sonnenblumen')
  await editor.getByTestId('input-name').fill('Saat 2026')
  await editor.getByTestId('save-input').click()
  await expect(editor).toBeHidden()
  const variety = page.getByTestId('seed-value-row').filter({ hasText: 'Saat 2026' })
  await expect(variety).toContainText('600')

  await page.getByRole('navigation').getByRole('link', { name: 'Betrieb', exact: true }).click()
  const rotations = page.getByTestId('standard-rotations')
  await rotations.getByTestId('add-rotation').click()
  const cards = rotations.getByTestId('crop-card')
  await expect(cards).toHaveCount(3)
  // Each year takes one key press; "n" pages on to other crops of the Farm.
  const first = await cards.first().locator('span').first().innerText()
  await page.keyboard.press('1')
  await expect(rotations.getByTestId('rotation-step')).toHaveCount(1)
  await expect(cards.first()).toBeEnabled()
  await page.keyboard.press('2')
  await expect(rotations.getByTestId('rotation-step')).toHaveCount(2)
  await expect(rotations.getByTestId('rotation-step').first()).toContainText(first.trim().split(/\s+\d/)[0]!)

  // Replacing the first year: select it and take another card.
  await rotations.getByTestId('rotation-step').first().click()
  await rotations.getByTestId('include-new').click()
  await rotations.getByTestId('rotation-add-step').click()
  await page.getByPlaceholder('Kultur suchen …').fill('Sonnenblumen')
  await page.getByRole('option', { name: /^Sonnenblumen/ }).first().click()
  await expect(rotations.getByTestId('rotation-step').first()).toContainText('Sonnenblumen')
  await expect(rotations.getByTestId('rotation-summary')).toContainText('Ø Deckungsbeitrag der Folge:')

  await rotations.getByTestId('save-rotation').click()
  await expect(rotations.getByTestId('standard-rotation')).toContainText('Sonnenblumen')
})

test('an operation planned once and pasted onto other Plots is one Task, and a tick records it', async ({ page }) => {
  const { email, password } = seedDemoAdmin('e2e-operations')
  await signIn(page, email, password)
  await openPlanning(page)
  await page.getByRole('tab', { name: 'Maßnahmen' }).click()

  const rowCells = (row: number) => page.locator(`revogr-data[col-type=rgCol] .rgCell[data-rgrow="${row}"]`)
  const cell = (row: number, column: number) => rowCells(row).and(page.locator(`[data-rgcol="${column}"]`))
  const own = page.getByTestId('operation-cell').filter({ hasText: 'Striegel · KW 14' })

  // Every Plot starts with the Base Sequence of its crop, shown but not planned.
  await expect(cell(0, 0).getByTestId('operation-suggestion')).toContainText('Bodenbearbeitung')

  await rowCells(0).getByRole('button', { name: 'Maßnahme hinzufügen' }).click()
  const editor = page.getByTestId('operation-editor')
  await editor.getByTestId('operation-type-mechanical_weed_control').click()
  await editor.getByTestId('operation-week').fill('14')
  await editor.getByTestId('operation-detail').click()
  await page.getByRole('option', { name: 'Striegel' }).click()
  await editor.getByTestId('operation-save').click()
  await expect(own).toHaveCount(1)

  // A click on the cell itself selects it, for copying; pasting onto other Plots adds it there.
  await own.click({ position: { x: 40, y: 10 } })
  await page.keyboard.press('Control+c')
  await cell(1, 0).click({ position: { x: 40, y: 10 } })
  await cell(3, 0).click({ position: { x: 40, y: 10 }, modifiers: ['Shift'] })
  await page.keyboard.press('Control+v')
  await expect(own).toHaveCount(4)

  await page.keyboard.press('Control+z')
  await expect(own).toHaveCount(1)
  await page.keyboard.press('Control+y')
  await expect(own).toHaveCount(4)

  await rowCells(0).filter({ has: own }).getByRole('button', { name: 'Als erledigt markieren' }).click()
  await page.getByTestId('tick-confirm').click()
  await expect(rowCells(0).getByRole('button', { name: 'Doch nicht erledigt' })).toBeVisible()

  // The selected Suggestion with the button above, one with its tick, then all the others.
  const tillage = cell(0, 0).getByTestId('operation-suggestion')
  await tillage.click({ position: { x: 40, y: 10 } })
  await page.getByTestId('confirm-selected').click()
  await expect(cell(0, 0).getByTestId('operation-cell')).toContainText('Bodenbearbeitung')
  const sowing = cell(0, 1).getByRole('button', { name: 'Vorschlag übernehmen' })
  await sowing.click()
  await expect(cell(0, 1).getByTestId('operation-cell')).toContainText('Aussaat')
  await page.getByTestId('confirm-all').click()
  await expect(page.getByTestId('operation-suggestion')).toHaveCount(0)
  await page.keyboard.press('Control+z')
  await expect(page.getByTestId('operation-suggestion').first()).toBeVisible()

  await page.getByRole('link', { name: 'Aufgaben', exact: true }).click()
  const card = page.getByText('Mechanische Beikrautregulierung · Striegel')
  await expect(card).toHaveCount(1)
})

test('a planned application shows in the Planned Balance until it is ticked', async ({ page }) => {
  const { email, password } = seedDemoAdmin('e2e-fertilisation')
  await signIn(page, email, password)
  const me = await (await page.request.get('/api/me')).json()
  const created = await page.request.post(`/api/farms/${me.memberships[0].farm.id}/farm-inputs`, {
    data: { kind: 'fertiliser', name: 'Rindermist', category: 'solid_manure', unit: 't', total_n: 5, value_source: 'standard_value', source_reference: 'RSD' }
  })
  expect(created.status()).toBe(201)

  await page.getByRole('link', { name: 'Planung', exact: true }).click()
  await page.getByRole('tab', { name: 'Düngung' }).click()
  await page.getByTestId('plot-crop-pill').filter({ hasText: 'Winterroggen' }).click()
  // Column 0 stands for the folded Plot group; the applications follow.
  const cell = (column: number) => page.locator(`revogr-data[col-type=rgCol] .rgCell[data-rgrow="0"][data-rgcol="${column + 1}"]`)
  const figure = (key: string) => page.getByTestId(`balance-${key}`)

  await cell(0).getByRole('button', { name: 'Maßnahme hinzufügen' }).click()
  const editor = page.getByTestId('operation-editor')
  await editor.getByTestId('operation-week').fill('14')
  await editor.getByTestId('operation-detail').click()
  await page.getByRole('option', { name: 'Rindermist' }).click()
  await editor.getByTestId('operation-amount').fill('10')
  await editor.getByTestId('operation-save').click()
  await expect(cell(0).getByTestId('operation-cell')).toContainText('Rindermist')

  // Recorded → with the open applications.
  await expect(figure('applied')).toHaveText('0,0 → 22,8')

  await cell(0).getByRole('button', { name: 'Als erledigt markieren' }).click()
  await page.getByTestId('tick-confirm').click()
  await expect(figure('applied')).toHaveText('22,8')
})
