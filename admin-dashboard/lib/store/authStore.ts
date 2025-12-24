import { create } from 'zustand';
import type { AuthState } from '@/lib/types/auth';
import * as authApi from '@/lib/api/auth';

interface AuthStore extends AuthState {
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
  setToken: (token: string) => void;
}

export const useAuthStore = create<AuthStore>((set) => {
  // 로컬 스토리지에서 토큰 복원
  if (typeof window !== 'undefined') {
    const token = localStorage.getItem('accessToken');
    if (token) {
      set({ accessToken: token, isAuthenticated: true });
    }
  }

  return {
    admin: null,
    accessToken: null,
    isAuthenticated: false,

    login: async (email: string, password: string) => {
      try {
        const response = await authApi.login({ email, password });
        localStorage.setItem('accessToken', response.accessToken);
        localStorage.setItem('refreshToken', response.refreshToken);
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
      localStorage.removeItem('accessToken');
      localStorage.removeItem('refreshToken');
      set({ admin: null, accessToken: null, isAuthenticated: false });
    },

    setToken: (token: string) => {
      localStorage.setItem('accessToken', token);
      set({ accessToken: token, isAuthenticated: true });
    },
  };
});
