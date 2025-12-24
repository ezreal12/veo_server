import api from './client';
import type { User, UserDetail, UserListResponse, UserFilters, UserFormData } from '@/lib/types/user';

export async function getUsers(page: number = 1, filters?: UserFilters): Promise<UserListResponse> {
  const response = await api.get('/admin/users', {
    params: { page, limit: 10, ...filters },
  });
  return response.data;
}

export async function getUser(id: string): Promise<UserDetail> {
  const response = await api.get(`/admin/users/${id}`);
  return response.data;
}

export async function updateUser(id: string, data: UserFormData): Promise<User> {
  const response = await api.put(`/admin/users/${id}`, data);
  return response.data;
}

export async function deleteUser(id: string): Promise<void> {
  await api.delete(`/admin/users/${id}`);
}
