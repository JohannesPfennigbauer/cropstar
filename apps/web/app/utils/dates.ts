/** Today as an ISO calendar date in the browser's time zone, e.g. "2027-03-20". */
export function todayIso(now: Date = new Date()): string {
  const local = new Date(now.getTime() - now.getTimezoneOffset() * 60_000)
  return local.toISOString().slice(0, 10)
}

export function addDaysIso(iso: string, days: number): string {
  const [year, month, day] = iso.split('-').map(Number)
  return new Date(Date.UTC(year!, month! - 1, day! + days)).toISOString().slice(0, 10)
}

interface Timed {
  due_date: string | null
  planned_week?: string | null
}

/** The day a Task stands on: its due date, else the Monday of its planned week. */
export function taskDate(task: Timed): string | null {
  return task.due_date ?? task.planned_week ?? null
}

/**
 * Open Tasks whose due date, or without one whose planned week, has passed. Done and discarded
 * Tasks are never overdue.
 */
export function isOverdue(task: Timed & { status: string }, today: string): boolean {
  const last = task.due_date ?? (task.planned_week ? addDaysIso(task.planned_week, 6) : null)
  return task.status === 'open' && last !== null && last < today
}

/** The Monday of the ISO week `iso` falls in. */
export function weekStartIso(iso: string): string {
  const [year, month, day] = iso.split('-').map(Number)
  const weekday = (new Date(Date.UTC(year!, month! - 1, day!)).getUTCDay() + 6) % 7
  return addDaysIso(iso, -weekday)
}

/**
 * The due date when a Task is moved into the week starting `weekStart`: the same weekday as
 * before (Sunday, the last day of the week, for undated Tasks), but never before today.
 */
export function dueInWeek(due: string | null, weekStart: string, today: string): string {
  const weekday = due ? (new Date(`${due}T00:00:00Z`).getUTCDay() + 6) % 7 : 6
  const moved = addDaysIso(weekStart, weekday)
  return moved < today ? today : moved
}

/** The ISO calendar week number (KW) of a date. */
export function isoWeek(iso: string): number {
  // The week's Thursday decides the year, and week 1 holds January 4th.
  const thursday = addDaysIso(weekStartIso(iso), 3)
  const year = Number(thursday.slice(0, 4))
  const firstThursday = addDaysIso(weekStartIso(`${year}-01-04`), 3)
  const days = (Date.parse(thursday) - Date.parse(firstThursday)) / 86_400_000
  return 1 + Math.round(days / 7)
}
