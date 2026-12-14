import { TELLING_DETAIL } from '~/utils/operation-details'

interface Nameable {
  title: string | null
  operation_type: string | null
  /** Planned (or for the log: actual) details, which name the Operation when there is no title. */
  details?: object | null
  /** The Farm Input the details refer to, if any. */
  inputName?: string | null
  /** A Task as the API returns it names itself from its plan. */
  planned_details?: object | null
  planned_input?: { farm_input: { name: string } } | null
}

/**
 * A Task's name: its title, or for an Operation without one its type and the telling detail of its
 * plan: the seed or fertiliser, else the implement, material, purpose or product
 * ("Bodenbearbeitung · Grubber", "Düngung · Rindergülle").
 */
export function useTaskName() {
  const { t } = useI18n()
  return function taskName(task: Nameable): string {
    if (task.title) return task.title
    if (!task.operation_type) return t('app.tasks.untitled')
    const kind = t(`app.operationTypes.${task.operation_type}`)
    const naming = TELLING_DETAIL[task.operation_type]
    const details = (task.details ?? task.planned_details) as Record<string, unknown> | null | undefined
    const value = naming ? details?.[naming.key] : null
    const detail = (task.inputName ?? task.planned_input?.farm_input.name) || (naming && typeof value === 'string' ? t(`app.details.values.${naming.group}.${value}`) : null)
    return detail ? `${kind} · ${detail}` : kind
  }
}
