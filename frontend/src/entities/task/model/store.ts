import { create } from 'zustand';

import { apiError, tasksApi } from '@/shared/api';
import type { ListTasksTasksGetParams } from '@/shared/api';
import type { Task } from './types';

interface TaskState {
  items: Task[];
  total: number;
  loading: boolean;
  error: string | null;
  /** Загружает страницу с выбранными фильтрами и отменяет предыдущий запрос списка. */
  load: (params: ListTasksTasksGetParams) => Promise<void>;
  /** Отменяет загрузку и очищает список при уходе со страницы. */
  reset: () => void;
}

const initialState = { items: [], total: 0, loading: false, error: null };
let listRequest: AbortController | undefined;

/** Хранит текущую страницу задач. Ошибки загрузки доступны через поле `error`. */
export const useTaskStore = create<TaskState>((set) => ({
  ...initialState,

  async load(params) {
    listRequest?.abort();
    const controller = new AbortController();
    listRequest = controller;
    set({ loading: true, error: null });

    try {
      const { data } = await tasksApi.listTasksTasksGet(params, { signal: controller.signal });
      if (!controller.signal.aborted) set({ items: data.items, total: data.total });
    } catch (error) {
      if (!controller.signal.aborted) {
        set({ error: apiError(error, 'Не удалось загрузить задачи.') });
      }
    } finally {
      if (listRequest === controller) {
        listRequest = undefined;
        set({ loading: false });
      }
    }
  },

  reset() {
    listRequest?.abort();
    listRequest = undefined;
    set(initialState);
  },
}));
