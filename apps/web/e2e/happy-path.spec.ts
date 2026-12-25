import { expect, test } from '@playwright/test'
import { seedDemoAdmin, signIn } from './support'

test('plots, an Operation on two of them, its log, and a locked season', async ({ page }) => {
  // The longest walk through the app; more than the default time when run next to all others.
  test.slow()
  const { email, password } = seedDemoAdmin('e2e-happy-path')
  await signIn(page, email, password)

  // A fertiliser with its contents and their source, as kept under Farm › Farm inputs.
  const me = await (await page.request.get('/api/me')).json()
  const created = await page.request.post(`/api/farms/${me.memberships[0].farm.id}/farm-inputs`, {
    data: {
      kind: 'fertiliser',
      name: 'Rindergülle',
      unit: 'm3',
      total_n: 3.51,
      available_n: 2.14,
      p2o5: 1.39,
      k2o: 6.94,
      value_source: 'standard_value',
      source_reference: 'RSD, 8. Auflage'
    }
  })
  expect(created.status()).toBe(201)

  // The seeded Plots are on the overview, next to the map.
  await expect(page.getByTestId('plot-row').filter({ hasText: 'Winterroggen' })).toBeVisible()
  await expect(page.locator('canvas.maplibregl-canvas')).toBeVisible()

  await page.getByRole('link', { name: 'Aufgaben', exact: true }).click()
  await page.getByTestId('new-task').click()
  const editor = page.getByRole('dialog', { name: 'Neue Aufgabe' })
  await editor.getByLabel('Titel').fill('Gülle ausbringen')
  await editor.getByTestId('operation-type').getByRole('radio', { name: 'Düngung' }).click()
  await editor.getByTestId('task-areas').click()
  await page.getByRole('option', { name: /^1\.1 .*· Winterroggen$/ }).click()
  await page.getByRole('option', { name: /^2\.1 .*· Sonnenblumen$/ }).click()
  // A click outside closes the multi-select once its opening has settled.
  await expect(async () => {
    await editor.getByRole('heading', { name: 'Neue Aufgabe' }).click()
    await expect(page.getByRole('listbox')).toBeHidden({ timeout: 500 })
  }).toPass()
  const plan = editor.getByTestId('planned-details')
  await plan.getByTestId('details-farm_input_id').click()
  await page.getByRole('option', { name: 'Rindergülle' }).click()
  // Choosing slurry with contents per m³ leaves only units by volume.
  await expect(plan.getByTestId('details-unit')).toHaveText('m³/ha')
  await plan.getByLabel('Menge je ha').fill('20')
  await plan.getByLabel('Notiz').fill('Schleppschuh')
  await editor.getByRole('button', { name: 'Anlegen' }).click()

  const card = page.getByTestId('task-card').filter({ hasText: 'Gülle ausbringen' })
  await expect(card.getByTestId('operation-badge')).toHaveText('Düngung · 0/2')

  // An Operation needs no title: the type names the task. Plots are found by number, Field or crop.
  await page.getByTestId('new-task').click()
  await editor.getByTestId('operation-type').getByRole('radio', { name: 'Bodenbearbeitung' }).click()
  await expect(editor.getByLabel('Titel')).toHaveAttribute('placeholder', 'Bodenbearbeitung')
  await editor.getByTestId('task-areas').click()
  await expect(page.getByRole('option', { name: /^\d/ }).first()).toHaveText(/^1\.1 .*· Winterroggen$/)
  await page.getByRole('option', { name: /^1\.1 / }).click()
  await expect(async () => {
    await editor.getByRole('heading', { name: 'Neue Aufgabe' }).click()
    await expect(page.getByRole('listbox')).toBeHidden({ timeout: 500 })
  }).toPass()
  await editor.getByRole('button', { name: 'Anlegen' }).click()
  await expect(page.getByTestId('task-card').filter({ hasText: 'Bodenbearbeitung' }).first()).toBeVisible()

  // Duplicating keeps the plan and the Plots; only what differs needs changing.
  await card.getByTestId('task-edit').click()
  const original = page.getByRole('dialog', { name: 'Aufgabe' })
  await original.getByTestId('duplicate-task').click()
  const copy = page.getByRole('dialog', { name: 'Neue Aufgabe' })
  await expect(copy).toContainText('Kopie von „Gülle ausbringen“')
  await copy.getByLabel('Titel').fill('Gülle nachlegen')
  await copy.getByRole('button', { name: 'Anlegen' }).click()
  await expect(page.getByTestId('task-card').filter({ hasText: 'Gülle nachlegen' }).getByTestId('operation-badge')).toHaveText('Düngung · 0/2')

  // Planned → Open → In progress; the next click records what really happened.
  const toasts = page.getByRole('region', { name: /Notifications/ })
  await card.click()
  await expect(toasts).toContainText('→ Offen')
  await card.click()
  await expect(toasts).toContainText('→ In Arbeit')
  // Only the rye is done today; the sunflowers stay Open.
  await card.click()
  const completion = page.getByRole('dialog', { name: 'Gülle ausbringen erledigen' })
  const rows = completion.getByTestId('complete-row')
  await expect(rows.first().getByLabel('Menge je ha')).toHaveValue('20')
  await expect(rows.first().getByLabel('Notiz')).toHaveValue('Schleppschuh')
  await rows.nth(1).getByRole('checkbox').click()
  await rows.first().getByLabel('Menge je ha').fill('18')
  await completion.getByTestId('record-operations').click()
  await expect(card.getByTestId('operation-badge')).toHaveText('Düngung · 1/2')

  await page.getByRole('link', { name: 'Übersicht', exact: true }).click()
  await page.getByTestId('plot-row').filter({ hasText: 'Winterroggen' }).click()
  // Activities open as a spiral; the table shows the full details.
  await expect(page.getByTestId('plot-activities-spiral').getByTestId('activity-card').filter({ hasText: 'Düngung · Gülle ausbringen' })).toBeVisible()
  await page.getByTestId('activities-view-table').click()
  const history = page.getByTestId('plot-history')
  await expect(history.getByTestId('plot-log-row')).toContainText('Düngung · Gülle ausbringen')
  await expect(history.getByTestId('plot-log-row')).toContainText('Rindergülle · 18 m³/ha · Schleppschuh')
  await expect(page.getByTestId('nutrients-applied')).toContainText('≙ 63,2 kg N (38,5 jahreswirksam) · 25 kg P₂O₅ · 124,9 kg K₂O je ha')
  await expect(page.getByTestId('nutrients-applied')).toContainText('Richtwert · RSD, 8. Auflage')
  const plotPage = page.url()

  // Ctrl+click adds Plots to the open one, in the list as on the map; they get one Task together.
  await page.getByTestId('plot-row').filter({ hasText: 'Sonnenblumen' }).click({ modifiers: ['ControlOrMeta'] })
  await expect(page.getByTestId('picked-bar')).toContainText('2 Schläge ausgewählt')
  await expect(page.getByTestId('plot-panel')).toBeHidden()
  await page.getByTestId('task-for-picked').click()
  const forPicked = page.getByRole('dialog', { name: 'Neue Aufgabe' })
  await expect(forPicked.getByTestId('task-areas')).toContainText(/1\.1 .*Winterroggen/)
  await expect(forPicked.getByTestId('task-areas')).toContainText(/2\.1 .*Sonnenblumen/)
  await forPicked.getByLabel('Titel').fill('Feldbegehung')
  await forPicked.getByRole('button', { name: 'Anlegen' }).click()
  await expect(page.getByTestId('picked-bar')).not.toContainText('ausgewählt')

  // The season is closed: everything referring to it becomes read-only.
  await page.getByTestId('lock-year').click()
  await page.getByTestId('confirm-lock').click()
  await expect(page.getByTestId('unlock-year')).toBeVisible()
  // Who locked it, and when, shows on hover.
  await page.mouse.move(0, 0)
  await page.getByTestId('unlock-year').hover()
  await expect(page.getByText(new RegExp(`Gesperrt von ${email.split('@')[0]} .*· Erntejahr 2026 entsperren`)).first()).toBeAttached()

  await page.goto(plotPage)
  await expect(page.getByTestId('plot-panel').getByTestId('lock-notice')).toBeVisible()
  await expect(page.getByTestId('new-plot-task')).toBeDisabled()

  // The history's heading leads to the Plot's Tasks; a locked season refuses moving them.
  await page.getByTestId('plot-history-link').click()
  await expect(page.getByTestId('plot-filter')).toContainText('Schlag 1.1')
  await card.click()
  await expect(toasts).toContainText('Das Erntejahr ist gesperrt.')
  await card.getByTestId('task-edit').click()
  const locked = page.getByRole('dialog', { name: 'Aufgabe' })
  await expect(locked.getByTestId('lock-notice')).toBeVisible()
  await expect(locked.getByLabel('Titel')).toBeDisabled()
  await expect(locked.getByRole('button', { name: 'Speichern' })).toHaveCount(0)
})
