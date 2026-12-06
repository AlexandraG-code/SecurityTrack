import axios from 'axios';
import { create } from 'zustand';

import { api, apiError, authApi } from '@/shared/api';
import type { LoginRequest, RegisterRequest, UserResponse } from '@/shared/api';

const sessionKey = 'securitytrack.accessToken';
const savedToken = sessionStorage.getItem(sessionKey);

interface AuthState {
  token: string | null;
  user: UserResponse | null;
  restoreError: string | null;
  /** Проверяет сохранённый токен запросом профиля. При сбое сети позволяет повторить проверку. */
  restore: () => Promise<void>;
  /** Сохраняет токен после успешной загрузки профиля. Ошибку обрабатывает форма входа. */
  login: (credentials: LoginRequest) => Promise<void>;
  /** Создаёт аккаунт. Сессия начнётся после входа. */
  register: (registration: RegisterRequest) => Promise<void>;
  /** Очищает сессию в памяти и в хранилище вкладки. */
  logout: () => void;
}

/** Управляет сессией в пределах вкладки и восстанавливает её после перезагрузки. */
export const useAuthStore = create<AuthState>((set, get) => ({
  token: savedToken,
  user: null,
  restoreError: null,

  async restore() {
    const token = get().token;
    if (!token) return;

    set({ restoreError: null });
    try {
      const { data: user } = await authApi.profileAuthProfileGet({
        headers: { Authorization: `Bearer ${token}` },
      });
      if (get().token === token) set({ user });
    } catch (error) {
      if (get().token === token) {
        set({ restoreError: apiError(error, 'Не удалось загрузить профиль.') });
      }
    }
  },

  async login(credentials) {
    const { data } = await authApi.loginAuthLoginPost(credentials);
    const token = data.access_token;
    const { data: user } = await authApi.profileAuthProfileGet({
      headers: { Authorization: `Bearer ${token}` },
    });
    sessionStorage.setItem(sessionKey, token);
    set({ token, user, restoreError: null });
  },

  async register(registration) {
    await authApi.registerAuthRegisterPost(registration);
  },

  logout() {
    sessionStorage.removeItem(sessionKey);
    set({ token: null, user: null, restoreError: null });
  },
}));

api.interceptors.request.use((config) => {
  const { token } = useAuthStore.getState();
  if (token && !config.headers.has('Authorization')) {
    config.headers.set('Authorization', `Bearer ${token}`);
  }
  return config;
});

/** Завершает текущую сессию, только если сервер отклонил именно её токен. */
api.interceptors.response.use(undefined, (error: unknown) => {
  const { token, logout } = useAuthStore.getState();
  if (
    token &&
    axios.isAxiosError(error) &&
    error.response?.status === 401 &&
    error.config?.headers.get('Authorization') === `Bearer ${token}`
  ) {
    logout();
  }
  return Promise.reject(error);
});
