import api from './client';
import type { LoginRequest, LoginResponse } from '@/lib/types/auth';

export async function login(data: LoginRequest): Promise<LoginResponse> {
  const response = await api.post('/auth/login', data);
  return response.data;
}

export async function logout(): Promise<void> {
  // 클라이언트 측에서 토큰 제거
  if (typeof window !== 'undefined') {
    localStorage.removeItem('accessToken');
    localStorage.removeItem('refreshToken');
  }
}
