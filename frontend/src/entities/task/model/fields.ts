import dayjs from 'dayjs'
import utc from 'dayjs/plugin/utc'

import type { TaskPriority, TaskStatus } from './types'

dayjs.extend(utc)

export const statusLabels = {
  pending: 'Открыта',
  in_progress: 'В работе',
  done: 'Выполнена',
} satisfies Record<TaskStatus, string>

export const priorityLabels = {
  low: 'Низкий',
  medium: 'Средний',
  high: 'Высокий',
} satisfies Record<TaskPriority, string>

export const statusOptions = Object.entries(statusLabels).map(([value, label]) => ({ value, label }))
export const priorityOptions = Object.entries(priorityLabels).map(([value, label]) => ({ value, label }))

/**
 * Переводит срок исправления из UTC в часовой пояс браузера.
 *
 * @param deadline Значение из API. Время без указания пояса трактуется как UTC.
 * @returns Дата для показа в таблице и редактирования в календаре.
 */
export function localDeadline(deadline: string) {
  return dayjs.utc(deadline).local()
}
