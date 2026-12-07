import axios from 'axios';
import { getAdmin } from './generated/admin';
import { getAuth } from './generated/auth';
import { getTasks } from './generated/tasks';

/** Транспорт для сгенерированных клиентов. Vite и Nginx проксируют запросы с префиксом `/api`. */
export const api = axios.create({
  baseURL: '/api',
  timeout: 15_000,
});

export const authApi = getAuth(api);
export const adminApi = getAdmin(api);
export const tasksApi = getTasks(api);

/**
 * Преобразует ошибку запроса в сообщение для формы или страницы.
 *
 * @param error Ошибка, полученная при выполнении запроса.
 * @param fallback Сообщение для случая, когда ответ не содержит подходящей подсказки.
 * @returns Текст ошибки для отображения в интерфейсе.
 */
export function apiError(error: unknown, fallback: string): string {
  if (!axios.isAxiosError(error)) return fallback;

  const { response } = error;
  const detail: unknown = response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (response?.status === 422) return 'Проверьте заполнение полей.';
  if (!response || (response.status === 500 && response.data === '') ||
      [502, 503, 504].includes(response.status)) {
    return 'Сервер недоступен. Попробуйте ещё раз.';
  }
  return fallback;
}
