import { expect, test } from '@playwright/test'

test('a task moves across the board with clicks, and back with undo', async ({ page }) => {
  await page.goto('/app/register')
  await page.getByLabel('Name deines Betriebs').fill('Hof Aufgaben')
  await page.getByLabel('Dein Name').fill('E2E Person')
  await page.getByLabel('E-Mail').fill(`e2e-tasks-${Date.now()}@example.at`)
  await page.getByLabel('Passwort').fill('correct horse battery')
  await page.getByRole('button', { name: 'Konto und Betrieb anlegen' }).click()
  await expect(page.getByTestId('current-farm')).toHaveText('Hof Aufgaben')

  await page.getByRole('link', { name: 'Aufgaben' }).click()
  await expect(page.getByText('Keine Aufgaben')).toBeVisible()

  await page.getByTestId('new-task').click()
  const dialog = page.getByRole('dialog')
  // The title has the focus; a general task cannot go without one.
  await expect(dialog.getByLabel('Titel')).toBeFocused()
  await dialog.getByRole('button', { name: 'Anlegen' }).click()
  await expect(dialog.getByText('Bitte ausfüllen.')).toBeVisible()
  await dialog.getByLabel('Titel').fill('Hecke am Kellerberg schneiden')
  // The message goes away as soon as there is a title; wait for the layout to settle.
  await expect(dialog.getByText('Bitte ausfüllen.')).toBeHidden()
  await dialog.getByRole('radio', { name: 'Hoch' }).click()
  await expect(dialog.getByRole('radio', { name: 'Hoch' })).toBeChecked()
  await expect(dialog.getByTestId('task-assignee').getByRole('radio', { name: 'Ich' })).toBeChecked()
  await dialog.getByLabel('Titel').press('Control+Enter')

  const board = page.getByTestId('task-board')
  await expect(board.getByTestId('board-column')).toHaveText(['Geplant', 'Offen', 'In Arbeit', 'Erledigt'])
  await expect(board.getByTestId('board-lane')).toHaveText(['Ohne Datum', /diese Woche/])
  const card = board.getByTestId('task-card').filter({ hasText: 'Hecke am Kellerberg schneiden' })
  await expect(card.getByTestId('task-priority')).toHaveAttribute('data-priority', 'high')

  // The dot next to the pencil changes the priority without moving the task.
  await card.getByTestId('task-priority').click()
  await page.getByTestId('priority-picker').getByRole('menuitemradio', { name: 'Niedrig' }).click()
  await expect(card.getByTestId('task-priority')).toHaveAttribute('data-priority', 'low')
  await expect(board.locator('[data-testid="board-cell"][data-lane="none"]').first()).toContainText('Hecke am Kellerberg schneiden')

  // Each click moves it one status on; the last one records it as done.
  const toasts = page.getByRole('region', { name: /Notifications/ })
  await card.click()
  await expect(toasts).toContainText('→ Offen')
  await card.click()
  await expect(toasts).toContainText('→ In Arbeit')
  await card.click()
  await expect(toasts).toContainText('„Hecke am Kellerberg schneiden“ erledigt')
  await expect(card).toHaveClass(/opacity-70/)

  await toasts.getByRole('button', { name: 'Rückgängig' }).last().click()
  await expect(card).not.toHaveClass(/opacity-70/)

  // A double click opens it.
  await card.dblclick()
  await expect(page.getByRole('dialog', { name: 'Aufgabe' })).toBeVisible()
  await expect(page.getByTestId('task-stage').getByRole('radio', { name: 'In Arbeit' })).toBeChecked()
})

test('a task is dragged into another status and week, and back with undo', async ({ page }) => {
  await page.goto('/app/register')
  await page.getByLabel('Name deines Betriebs').fill('Hof Ziehen')
  await page.getByLabel('Dein Name').fill('E2E Person')
  await page.getByLabel('E-Mail').fill(`e2e-drag-${Date.now()}@example.at`)
  await page.getByLabel('Passwort').fill('correct horse battery')
  await page.getByRole('button', { name: 'Konto und Betrieb anlegen' }).click()
  await expect(page.getByTestId('current-farm')).toHaveText('Hof Ziehen')

  await page.getByRole('link', { name: 'Aufgaben' }).click()
  await page.getByTestId('new-task').click()
  const dialog = page.getByRole('dialog')
  await dialog.getByLabel('Titel').fill('Zaun reparieren')
  await dialog.getByRole('button', { name: 'Anlegen' }).click()

  const board = page.getByTestId('task-board')
  const card = board.getByTestId('task-card').filter({ hasText: 'Zaun reparieren' })
  const cell = (lane: string, column: number) => board.locator(`[data-testid="board-cell"][data-lane="${lane}"]`).nth(column)
  await expect(cell('none', 0)).toContainText('Zaun reparieren')

  // Across columns: a different status, same lane.
  await card.dragTo(cell('none', 2))
  const toasts = page.getByRole('region', { name: /Notifications/ })
  await expect(toasts).toContainText('→ In Arbeit')
  await expect(cell('none', 2)).toContainText('Zaun reparieren')

  // Down into this week: it gets a due date.
  const thisWeek = await board.locator('[data-testid="board-cell"]:not([data-lane="none"])').first().getAttribute('data-lane')
  await card.dragTo(cell(thisWeek!, 2))
  await expect(cell(thisWeek!, 2)).toContainText('Zaun reparieren')
  await expect(card).toContainText(/20\d\d/)

  await toasts.getByRole('button', { name: 'Rückgängig' }).last().click()
  await expect(cell('none', 2)).toContainText('Zaun reparieren')

  // The plus in a cell takes a line: Enter creates it there, with that status and week.
  await cell(thisWeek!, 1).getByTestId('board-add').click()
  const quick = cell(thisWeek!, 1).getByTestId('quick-entry').getByRole('textbox')
  await expect(quick).toBeFocused()
  await quick.fill('Wasserfass holen')
  await quick.press('Enter')
  await expect(cell(thisWeek!, 1).getByTestId('task-card').filter({ hasText: 'Wasserfass holen' })).toBeVisible()

  // Typing the start of an Operation Type suggests it; Tab takes it into the form for the plan.
  await quick.fill('dün')
  await expect(cell(thisWeek!, 1).getByTestId('quick-suggestions')).toContainText('Düngung')
  await quick.press('Tab')
  const editor = page.getByRole('dialog', { name: 'Neue Aufgabe' })
  await expect(editor.getByTestId('operation-type').getByRole('radio', { name: 'Düngung' })).toBeChecked()
  await expect(editor.getByTestId('task-stage').getByRole('radio', { name: 'Offen' })).toBeChecked()
  await expect(editor.getByLabel('Titel')).toHaveValue('')
  await expect(editor.getByLabel('Titel')).toHaveAttribute('placeholder', 'Düngung')

  // Recording done work is the last status; the date then says when it happened.
  await editor.getByTestId('task-stage').getByRole('radio', { name: 'Erledigt' }).click()
  await expect(editor.getByLabel('Erledigt am')).toHaveValue(/^\d{4}-\d{2}-\d{2}$/)
  await expect(editor.getByTestId('task-stage').getByRole('radio', { name: 'Erledigt' })).toBeChecked()
})
