import type { TaskCreate } from '@/shared/api';

export type { TaskResponse as Task, TaskPriority, TaskStatus } from '@/shared/api';

/** Поля формы, выведенные из OpenAPI. Пустой срок при создании рассчитывает сервер. */
export type TaskInput = Required<Pick<TaskCreate, 'title' | 'description' | 'status' | 'priority'>>
  & Pick<TaskCreate, 'deadline'>;
