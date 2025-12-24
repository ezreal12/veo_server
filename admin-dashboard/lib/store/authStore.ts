import { create } from 'zustand';
import type { AuthState } from '@/lib/types/auth';
import * as authApi from '@/lib/api/auth';

interface AuthStore extends AuthState {
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
  setToken: (token: string) => void;
}

export const useAuthStore = create<AuthStore>((set) => {
  // 클라이언트 전용 초기화 (SSR 안전)
  const token = typeof window !== 'undefined' ? localStorage.getItem('accessToken') : null;

  return {
    admin: null,
    accessToken: token,
    isAuthenticated: !!token,

    login: async (email: string, password: string) => {
      try {
        const response = await authApi.login({ email, password });
        // SSR 안전 처리
        if (typeof window !== 'undefined') {
          localStorage.setItem('accessToken', response.accessToken);
          localStorage.setItem('refreshToken', response.refreshToken);
        }
        set({
          admin: response.admin,
          accessToken: response.accessToken,
          isAuthenticated: true,
        });
      } catch (error) {
        throw error;
      }
    },

    logout: () => {
      // SSR 안전 처리
      if (typeof window !== 'undefined') {
        localStorage.removeItem('accessToken');
        localStorage.removeItem('refreshToken');
      }
      set({ admin: null, accessToken: null, isAuthenticated: false });
    },

    setToken: (token: string) => {
      // SSR 안전 처리
      if (typeof window !== 'undefined') {
        localStorage.setItem('accessToken', token);
      }
      set({ accessToken: token, isAuthenticated: true });
    },
  };
});
