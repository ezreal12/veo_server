import { useAuthStore } from '@/lib/store/authStore';

export function useAuth() {
  const { admin, isAuthenticated, login, logout } = useAuthStore();

  return {
    admin,
    isAuthenticated,
    login,
    logout,
  };
}
